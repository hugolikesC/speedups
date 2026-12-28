"""Carry a small lookup across blocks and index direct results only on demand."""


def run(function, items):
    n = len(items)
    if n >= 64:
        kind = type(items[0])
        if kind is int or kind is str or kind is bytes:
            for item in items:
                if type(item) is not kind:
                    break
            else:
                try:
                    return _blocks(function, items)
                except StopIteration as error:
                    raise RuntimeError("callback raised StopIteration") from error
    result = tuple(map(function, items))
    if len(result) != n:
        raise RuntimeError("callback raised StopIteration")
    return result


def _blocks(function, items):
    output = []
    memo = {}
    previous = ()
    old_sample = None
    for start in range(0, len(items), 1024):
        part = items[start:start + 1024]
        n = len(part)
        if part == previous:
            output.extend(output[-n:])
            continue

        if memo and part[0] in memo:
            try:
                hits = tuple(map(memo.__getitem__, part))
            except KeyError:
                pass
            else:
                output.extend(hits)
                previous, old_sample = part, None
                continue

        probe = part if n <= 48 else part[:16] + part[16:-16:17] + part[-16:]
        sample = set(probe)
        m = len(probe)
        repeated = 2 * n * (m - len(sample)) >= m * m
        overlap = old_sample is not None and len(sample & old_sample) >= 3
        if overlap:
            # Promote the last direct block using the results already emitted.
            if len(memo) + len(previous) + n > 4096:
                memo.clear()
            memo.update(zip(previous, output[-len(previous):]))

        if repeated or overlap or (memo and (part[0] in memo or part[-1] in memo)):
            if len(memo) + n > 4096:
                memo.clear()
            if not memo:
                memo = dict.fromkeys(part)
                for key in memo:
                    memo[key] = function(key)
            else:
                for key in dict.fromkeys(part):
                    if key not in memo:
                        memo[key] = function(key)
            output.extend(map(memo.__getitem__, part))
            old_sample = None
        else:
            output.extend(map(function, part))
            if len(output) != start + n:
                raise RuntimeError("callback raised StopIteration")
            old_sample = sample
        previous = part
    return tuple(output)
