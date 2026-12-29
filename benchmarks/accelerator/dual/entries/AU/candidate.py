"""Small batches with renewed checks for shared intermediate values."""


def _group(block, identical, repeat):
    # Test a run and a spread of positions, without calling either stage.
    if len(block) < 16:
        return None
    kind = type(block[0])
    if kind is not str and kind is not int and kind is not bytes:
        return None
    step = len(block) // 16
    sample = block[:8] + block[8::step]
    if not all(map(identical, map(type, sample), repeat(kind))):
        return None
    if len(set(sample)) == len(sample):
        return None
    if not all(map(identical, map(type, block), repeat(kind))):
        return None
    keys = dict.fromkeys(block)
    return keys if 2 * len(keys) <= len(block) else None


def _resolve(prepare, finish, source, tables, active):
    stream = map(prepare, source)
    row = []
    add = row.append
    current, misses = None, 0
    for value in stream:
        kind = type(value)
        if kind is not current:
            current = kind
            if kind is int or kind is str or kind is bytes:
                table = tables[kind]
                find = table.get
            else:
                table = None
        if table is not None:
            entry = find(value)
            if entry is not None:
                add(entry[0])
                continue
        result = finish(value)
        add(result)
        if table is not None:
            if len(table) == 1024:
                table.clear()
            # Wrap every result so the miss test never examines it.
            table[value] = (result,)
        misses += 1
        if not active and misses == 32 and len(row) == 32:
            row.extend(map(finish, stream))
            misses = len(row)
            break
    if len(row) != len(source):
        raise RuntimeError("callback raised StopIteration")
    return row, (len(row) - misses) * 8 >= len(row)


def run(prepare, finish, items):
    if len(items) < 16:
        values = tuple(map(finish, map(prepare, items)))
        if len(values) != len(items):
            raise RuntimeError("callback raised StopIteration")
        return values

    from itertools import repeat
    from operator import is_, itemgetter

    tables = {int: {}, str: {}, bytes: {}}
    raw, raw_kind = {}, None
    output, active = [], False
    width = 256
    try:
        for start in range(0, len(items), width):
            block = items[start:start + width]
            if start:
                base = start - width
                t = type(block[0])
                eligible = t is int or t is str or t is bytes
                if eligible and type(items[base]) is t and block[0] == items[base]:
                    prior = items[base:base + len(block)]
                    if all(map(is_, map(type, prior + block), repeat(t))) and prior == block:
                        output.extend(output[base:base + len(block)])
                        continue
            keys = _group(block, is_, repeat)
            if keys is None:
                row, active = _resolve(prepare, finish, block, tables, active)
                output.extend(row)
            else:
                kind = type(block[0])
                if kind is not raw_kind:
                    raw.clear()
                    raw_kind = kind
                needed = [key for key in keys if key not in raw] if raw else keys
                if len(raw) + len(needed) > width:
                    raw.clear()
                    needed = keys
                if needed:
                    row, active = _resolve(prepare, finish, needed, tables, active)
                    raw.update(zip(needed, row))
                output.extend(itemgetter(*block)(raw))
    except StopIteration as exc:
        raise RuntimeError("callback raised StopIteration") from exc
    return tuple(output)
