"""Detect reusable regions throughout a single ordered map."""


def _direct(function, items):
    values = tuple(map(function, items))
    if len(values) != len(items):
        raise RuntimeError("callback raised StopIteration")
    return values


def _blocks(function, items):
    out = []
    memo = {}
    previous = ()
    for start in range(0, len(items), 512):
        part = items[start:start + 512]
        if part == previous:
            out.extend(out[-len(part):])
            continue
        if not memo and previous and part[0] in previous:
            memo.update(zip(previous, out[-len(previous):]))
        previous = part

        # Copy hits up to the first miss. No callback runs inside this try.
        if memo:
            try:
                out.extend(map(memo.__getitem__, part))
                continue
            except KeyError:
                part = part[len(out) - start:]

        if len(memo) + len(part) > 4096:
            memo.clear()
        if part[0] == part[-1] and part.count(part[0]) == len(part):
            value = memo[part[0]] = function(part[0])
            out.extend((value,) * len(part))
            continue

        # Include adjacent tail keys so a cycle need not align with the stride.
        sample = part[:-8:8] + part[-8:]
        if len(set(sample)) == len(sample) and (not memo or memo.keys().isdisjoint(sample)):
            out.extend(_direct(function, part))
            continue

        if not memo:
            memo = dict.fromkeys(part)
            for key in memo:
                memo[key] = function(key)
        else:
            for key in dict.fromkeys(part):
                if key not in memo:
                    memo[key] = function(key)
        out.extend(map(memo.__getitem__, part))
    return tuple(out)


def run(function, items):
    if len(items) < 32:
        return _direct(function, items)
    kind = type(items[0])
    if kind is not int and kind is not str and kind is not bytes:
        return _direct(function, items)

    from itertools import repeat
    from operator import is_

    if not all(map(is_, map(type, items), repeat(kind))):
        return _direct(function, items)

    try:
        return _blocks(function, items)
    except StopIteration as error:
        raise RuntimeError("callback raised StopIteration") from error
