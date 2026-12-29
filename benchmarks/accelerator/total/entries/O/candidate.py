"""Block-local routing with a shared cache for the finishing step."""


def _signal(sample, previous):
    keys = set(sample)
    repeats = len(sample) - len(keys) + len(keys & previous)
    return keys, repeats * 16 >= len(sample)


def run(prepare, finish, items):
    n = len(items)
    if n < 24:
        return tuple(map(finish, map(prepare, items)))
    if items[0] == items[1] == items[-1] and items.count(items[0]) == n:
        return (finish(prepare(items[0])),) * n

    raw_seen, mid_seen = set(), set()
    final = whole = None
    answers = []
    for start in range(0, n, 1024):
        end = min(n, start + 1024)
        left = min(start + 32, end)
        right = max(left, end - 32)
        edges = items[start:left] + items[right:end]
        raw_seen, reuse_raw = _signal(edges, raw_seen)
        uniform = False
        if reuse_raw:
            block = items[start:end]
            reuse_mid = True
        else:
            # The two edges are disjoint. Their results feed the output.
            prepared = tuple(map(prepare, edges))
            mid_seen, reuse_mid = _signal(prepared, mid_seen)
            middle = map(prepare, items[left:right])
            if reuse_mid and len(mid_seen) == 1:
                middle = tuple(middle)
                uniform = middle.count(prepared[0]) == len(middle)
                if uniform and final is None and end == n:
                    answers.extend((finish(prepared[0]),) * (end - start))
                    continue

        # Cache local functions so no supplied callback metadata is read.
        if reuse_mid and final is None:
            from functools import cache

            final = cache(lambda key: finish(key))
        if reuse_raw:
            if whole is None:
                whole = cache(lambda item: final(prepare(item)))
            if len(raw_seen) == 1 and block.count(edges[0]) == len(block):
                answers.extend((whole(edges[0]),) * len(block))
            else:
                answers.extend(map(whole, block))
        elif uniform:
            answers.extend((final(prepared[0]),) * (end - start))
        else:
            apply = final if reuse_mid else finish
            answers.extend(map(apply, prepared[:32]))
            answers.extend(map(apply, middle))
            answers.extend(map(apply, prepared[32:]))
    return tuple(answers)
