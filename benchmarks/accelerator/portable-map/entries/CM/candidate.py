"""Map with ordered, bounded groups and delayed indexing of unique runs."""


def _direct(function, items):
    values = tuple(map(function, items))
    if len(values) != len(items):
        raise RuntimeError("callback raised StopIteration")
    return values


def run(function, items):
    n = len(items)
    if n < 16:
        return _direct(function, items)
    kind = type(items[0])
    if kind is not int and kind is not str and kind is not bytes:
        return _direct(function, items)
    for item in items:
        if type(item) is not kind:
            return _direct(function, items)

    from operator import itemgetter

    output = []
    table = {}
    previous = values = ()
    pending = None
    for start in range(0, n, 1024):
        block = items[start:start + 1024]
        if block == previous:
            output.extend(values)
            continue

        batch = None
        if table:
            try:
                batch = itemgetter(*block)(table)
                if len(block) == 1:
                    batch = (batch,)
            except KeyError:
                pass

        if batch is None:
            keys = dict.fromkeys(block)
            if pending and not pending.keys().isdisjoint(keys):
                # Overlap makes the previous block's computed values useful.
                table = dict(zip(previous, values))
            pending = None
            if len(keys) == len(block) and (not table or table.keys().isdisjoint(keys)):
                table.clear()
                batch = _direct(function, block)
                pending = keys
            else:
                if len(table) + len(keys) > 4096:
                    table = {key: table[key] for key in keys if key in table}
                try:
                    if table:
                        for key in keys:
                            if key not in table:
                                table[key] = function(key)
                    else:
                        table = keys
                        for key in keys:
                            table[key] = function(key)
                except StopIteration as exc:
                    raise RuntimeError("callback raised StopIteration") from exc
                batch = itemgetter(*block)(table) if len(block) > 1 else (table[block[0]],)

        if n <= 1024:
            return batch
        output.extend(batch)
        previous, values = block, batch
    return tuple(output)
