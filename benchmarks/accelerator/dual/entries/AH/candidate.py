def _slot(key):
    kind = type(key)
    if kind is int:
        return 0
    if kind is str:
        return 1
    return 2 if kind is bytes else -1


def _explore(prepare, finish, block, tables, absent, output):
    hits = [0] * 6
    for item in block:
        first = _slot(item)
        if first >= 0:
            result = tables[first].get(item, absent)
            if result is not absent:
                hits[first] += 1
                output.append(result)
                continue
        value = prepare(item)
        second = _slot(value)
        result = tables[second + 3].get(value, absent) if second >= 0 else absent
        if result is absent:
            result = finish(value)
            if second >= 0:
                tables[second + 3][value] = result
        else:
            hits[second + 3] += 1
        if first >= 0:
            tables[first][item] = result
        output.append(result)
    return hits


def run(prepare, finish, items):
    n = len(items)
    if n < 64:
        values = tuple(map(finish, map(prepare, items)))
        if len(values) != n:
            raise RuntimeError("callback raised StopIteration")
        return values
    absent = object()
    tables = [{}, {}, {}, {}, {}, {}]
    kinds = (int, str, bytes)
    output = []
    window = min(32, 8 + n // 32)
    gap = 384
    try:
        while len(output) < n:
            # Each explored position can add one key at each stage.
            if sum(map(len, tables)) + 2 * window > 4096:
                for table in tables:
                    table.clear()
            start = len(output)
            hits = _explore(prepare, finish, items[start:start + window], tables, absent, output)
            best = max(hits)
            if not best:
                start = len(output)
                stop = min(n, start + gap)
                output.extend(map(finish, map(prepare, items[start:stop])))
                if len(output) != stop:
                    raise RuntimeError("callback raised StopIteration")
                gap = min(2048, gap * 2 + 1)
                continue

            index = hits.index(best)
            raw = index < 3
            kind = kinds[index % 3]
            cache = tables[index]
            for table in tables:
                if table is not cache:
                    table.clear()
            get = cache.get
            width = 64 if best == 1 else 256
            gap = 384
            while len(output) < n:
                start = len(output)
                block = items[start:start + width]
                misses = 0
                keys = block if raw else map(prepare, block)
                for key in keys:
                    eligible = type(key) is kind
                    if eligible:
                        result = get(key, absent)
                        if result is not absent:
                            output.append(result)
                            continue
                    result = finish(prepare(key)) if raw else finish(key)
                    if eligible:
                        if len(cache) == 4096:
                            cache.clear()
                        cache[key] = result
                    output.append(result)
                    misses += 1
                if len(output) - start != len(block):
                    raise RuntimeError("callback raised StopIteration")
                if 8 * misses > 7 * len(block):
                    break
                width = min(512, 2 * width)
    except StopIteration as error:
        raise RuntimeError("callback raised StopIteration") from error
    return tuple(output)
