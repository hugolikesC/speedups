"""Reuse adjacent batches after checking the complete input type."""


def _direct(function, items):
    result = tuple(map(function, items))
    if len(result) != len(items):
        raise RuntimeError("callback raised StopIteration")
    return result


def run(function, items):
    if len(items) < 64:
        return _direct(function, items)
    kind = type(items[0])
    if kind is not int and kind is not str and kind is not bytes:
        return _direct(function, items)
    for item in items:
        if type(item) is not kind:
            return _direct(function, items)

    try:
        if items[0] == items[-1] and items.count(items[0]) == len(items):
            return (function(items[0]),) * len(items)
        return _blocks(function, items)
    except StopIteration as exc:
        raise RuntimeError("callback raised StopIteration") from exc


def _blocks(function, items):
    out = []
    cache = {}
    prior, old_sample, indexed = (), set(), False
    for start in range(0, len(items), 1024):
        block = items[start:start + 1024]
        n = len(block)
        if block == prior:
            out.extend(out[start - n:])
            continue

        mid = n // 2
        probe = block if n < 80 else block[:24] + block[mid:mid + 24] + block[-16:]
        sample = set(probe)
        overlap = len(sample & old_sample) >= 2
        reuse = overlap or len(probe) - len(sample) >= 4

        if not reuse:
            if n == len(items):
                return _direct(function, items)
            out.extend(map(function, block))
            if len(out) != start + n:
                raise RuntimeError("callback raised StopIteration")
        else:
            # Reserve room even if every remaining key is new.
            reserve = n + (len(prior) if overlap and not indexed else 0)
            if len(cache) + reserve > 4096:
                cache.clear()
                indexed = False
            if overlap and not indexed:
                cache.update(zip(prior, out[start - len(prior):]))

            # Consume hits in order. Only dictionary lookups can fail here.
            if block[0] in cache:
                try:
                    out.extend(map(cache.__getitem__, block))
                except KeyError:
                    pass
            done = len(out) - start
            if done < n:
                tail = block[done:]
                for key in dict.fromkeys(tail):
                    if key not in cache:
                        cache[key] = function(key)
                out.extend(map(cache.__getitem__, tail))
        prior, old_sample, indexed = block, sample, reuse
    return tuple(out)
