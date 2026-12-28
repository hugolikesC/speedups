"""Reuse within a transaction and across neighboring blocks of longer maps."""


def _blocks(function, items):
    out = []
    prior = {}
    filled = False
    for start in range(0, len(items), 2048):
        block = items[start:start + 2048]
        if filled:
            try:
                out.extend(map(prior.__getitem__, block))
            except KeyError:
                # Only cached values were appended. No callback is retried.
                del out[start:]
            else:
                continue

        keys = dict.fromkeys(block)
        if not prior.keys().isdisjoint(keys):
            if not filled:
                # Previous block was distinct. Pair its keys with the
                # output already produced, only now that reuse is certain.
                prior.update(zip(prior, out[start - len(prior):]))
            for key in keys:
                keys[key] = prior[key] if key in prior else function(key)
        elif len(keys) == len(block):
            out.extend(map(function, block))
            if len(out) != start + len(block):
                raise RuntimeError("callback raised StopIteration")
            prior, filled = keys, False
            continue
        else:
            for key in keys:
                keys[key] = function(key)
        out.extend(map(keys.__getitem__, block))
        prior, filled = keys, True
    return tuple(out)


def run(function, items):
    n = len(items)
    if not n:
        return ()
    try:
        if n == 1:
            return (function(items[0]),)
        kind = type(items[0])
        eligible = kind is str or kind is int or kind is bytes
        if n == 2:
            a, b = items
            if eligible and type(b) is kind and a == b:
                return (function(a),) * 2
            return function(a), function(b)

        if eligible:
            for item in items:
                if type(item) is not kind:
                    break
            else:
                if items[0] == items[-1] and items.count(items[0]) == n:
                    return (function(items[0]),) * n
                if n > 4096:
                    return _blocks(function, items)
                keys = dict.fromkeys(items)
                if len(keys) < n:
                    for key in keys:
                        keys[key] = function(key)
                    return tuple(map(keys.__getitem__, items))

        result = tuple(map(function, items))
        if len(result) != n:
            raise RuntimeError("callback raised StopIteration")
        return result
    except StopIteration as exc:
        raise RuntimeError("callback raised StopIteration") from exc
