"""Share repeated map results within and between neighboring blocks."""


def _direct(function, items):
    values = tuple(map(function, items))
    if len(values) != len(items):
        raise RuntimeError("callback raised StopIteration")
    return values


def _blocks(function, items, text):
    saved = {}
    pending = set()
    previous = None
    for start in range(0, len(items), 512):
        block = items[start:start + 512]
        if block == previous:
            yield values
            continue
        if saved and block[0] in saved:
            try:
                values = tuple(map(saved.__getitem__, block))
            except KeyError:
                pass
            else:
                previous = block
                pending.clear()
                yield values
                continue

        sample = block[:16] + block[-16:] if len(block) > 32 else block
        distinct = set(sample)
        promote = not pending.isdisjoint(distinct)
        new = distinct - pending if promote else distinct
        if saved:
            new = {key for key in new if key not in saved}
        hits = len(sample) - len(new)
        if hits >= 3 or (
            text and hits and sum(map(len, sample)) - sum(map(len, new)) >= 128
        ):
            if len(saved) > 2048:
                saved = {x: saved[x] for x in block if x in saved}
            if promote:
                # Only now pay to index the preceding direct result.
                saved.update(zip(previous, values))
            try:
                for key in dict.fromkeys(block):
                    if key not in saved:
                        saved[key] = function(key)
            except StopIteration as exc:
                raise RuntimeError("callback raised StopIteration") from exc
            values = tuple(map(saved.__getitem__, block))
            pending.clear()
        else:
            values = _direct(function, block)
            pending = distinct
        previous = block
        yield values


def run(function, items):
    if len(items) < 96:
        return _direct(function, items)
    kind = type(items[0])
    if kind is not str and kind is not bytes and kind is not int:
        return _direct(function, items)
    for item in items:
        if type(item) is not kind:
            return _direct(function, items)

    blocks = _blocks(function, items, kind is not int)
    if len(items) <= 512:
        return next(blocks)
    from itertools import chain
    return tuple(chain.from_iterable(blocks))
