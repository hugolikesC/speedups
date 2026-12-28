"""Map tiny batches directly and reconsider repetition in each larger block."""


def run(function, items):
    n = len(items)
    try:
        if n < 3:
            if n == 0:
                return ()
            if n == 1:
                return (function(items[0]),)
            return (function(items[0]), function(items[1]))

        if n >= 64:
            kind = type(items[0])
            if kind is int or kind is str or kind is bytes:
                for x in items:
                    if type(x) is not kind:
                        break
                else:
                    return _blocks(function, items)

        result = tuple(map(function, items))
        if len(result) != n:
            raise RuntimeError("callback raised StopIteration")
        return result
    except StopIteration as exc:
        raise RuntimeError("callback raised StopIteration") from exc


def _blocks(function, items):
    out = []
    cache = {}
    previous = ()
    for start in range(0, len(items), 512):
        part = items[start:start + 512]
        if part == previous:
            out.extend(out[-len(part):])
            continue
        previous = part

        if cache and part[0] in cache:
            try:
                out.extend(map(cache.__getitem__, part))
                continue
            except KeyError:
                # The prefix is already in out. Resume at the first miss.
                part = part[len(out) - start:]

        n = len(part)
        middle = part[n // 2]
        count = part.count(middle)
        if count == n:
            if middle not in cache:
                if len(cache) == 4096:
                    cache.clear()
                cache[middle] = function(middle)
            out.extend((cache[middle],) * n)
        elif count == 1 and part[0] != part[1] and part[-2] != part[-1]:
            out.extend(map(function, part))
            if len(out) != start + len(previous):
                raise RuntimeError("callback raised StopIteration")
        else:
            if len(cache) + n > 4096:
                cache.clear()
            for key in dict.fromkeys(part):
                if key not in cache:
                    cache[key] = function(key)
            out.extend(map(cache.__getitem__, part))
    return tuple(out)
