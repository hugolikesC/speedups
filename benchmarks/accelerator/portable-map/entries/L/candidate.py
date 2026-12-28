"""Map a single batch with local admission and a bounded reuse table."""


def _mapped(function, keys):
    values = tuple(map(function, keys))
    if len(values) != len(keys):
        raise RuntimeError("callback raised StopIteration")
    return values


def run(function, items):
    n = len(items)
    if n < 32:
        return _mapped(function, items)
    kind = type(items[0])
    if kind is not int and kind is not str and kind is not bytes:
        return _mapped(function, items)
    for x in items:
        if type(x) is not kind:
            return _mapped(function, items)

    out, memo = [], {}
    left, width, hot = 0, 128, False
    while left < n:
        wide = kind is not int and len(items[left]) >= 96
        right = min(n, left + min(width, 256 if wide else 1024))
        part = items[left:right]
        size = len(part)
        if (left >= size and part[0] == items[left - size]
                and part == items[left - size:left]):
            out.extend(out[left - size:left])
            left = right
            continue

        if hot:
            # Keep the resolved prefix. No user code runs in this try block.
            try:
                out.extend(map(memo.__getitem__, part))
            except KeyError:
                part = items[len(out):right]
            else:
                left, width = right, min(1024, width * 2)
                continue

        size = len(part)
        mid = size // 2
        if wide:
            # Compare two anchors before hashing any long new strings.
            repeated = part.count(part[0]) > 1 or part.count(part[mid]) > 1
        else:
            probe = part if size <= 32 else part[:8] + part[mid - 8:mid + 8] + part[-8:]
            repeated = len(probe) - len(set(probe)) >= 2

        use = False
        if repeated or (memo and (part[mid] in memo or part[-1] in memo)):
            keys = dict.fromkeys(part)
            needed = [x for x in keys if x not in memo]
            use = 4 * len(needed) <= 3 * size
        if use:
            if len(memo) + len(needed) > 3072:
                memo = {x: memo[x] for x in keys if x in memo}
            memo.update(zip(needed, _mapped(function, needed)))
            out.extend(map(memo.__getitem__, part))
        elif not out and right == n:
            return _mapped(function, items)
        else:
            out.extend(map(function, part))
            if len(out) != right:
                raise RuntimeError("callback raised StopIteration")

        width = min(1024, width * 2) if hot == use else 128
        if use and len(keys) <= width:
            # Align to a possible cycle. The next block still needs equality.
            width -= width % len(keys)
        hot, left = use, right
    return tuple(out)
