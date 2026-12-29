"""Choose sharing independently at the two boundaries of a total map."""


def _reuse(sample, seen):
    # Growth counts new keys across this sample and all preceding samples.
    possible = len(seen) + len(sample)
    seen.update(sample)
    return possible - len(seen) >= max(2, len(sample) // 32)


def _pending(block, table, out):
    # An all-hit block only needs one pass. Roll back partial gathers on a miss.
    if not table:
        return dict.fromkeys(block)
    if (block[0] == block[-1] and block[0] in table
            and block.count(block[0]) == len(block)):
        out.extend((table[block[0]],) * len(block))
        return ()
    mark = len(out)
    try:
        out.extend(map(table.__getitem__, block))
        return ()
    except KeyError:
        del out[mark:]
    from itertools import filterfalse
    return tuple(filterfalse(table.__contains__, dict.fromkeys(block)))


def _fill(block, table, keys, answers, out):
    table.update(zip(keys, answers))
    if len(table) == 1:
        out.extend((table[block[0]],) * len(block))
    else:
        out.extend(map(table.__getitem__, block))


def run(prepare, finish, items):
    n = len(items)
    if n < 64:
        return tuple(map(finish, map(prepare, items)))

    from itertools import islice
    span = max(512, (n + 7) // 8)
    width = 1 << (n.bit_length() // 2)
    seen_raw, seen_mid = set(), set()
    raw, mid, out = {}, {}, []
    for start in range(0, n, span):
        block = items[start:start + span]
        share = _reuse(block[::max(1, len(block) // width)], seen_raw)
        if share:
            todo = _pending(block, raw, out)
            if not todo:
                continue
            target = []
        else:
            todo, target = block, out

        rest = iter(todo)
        head = tuple(map(prepare, islice(rest, width)))
        if _reuse(head, seen_mid):
            keys = head + tuple(map(prepare, rest))
            fresh = _pending(keys, mid, target)
            if fresh:
                _fill(keys, mid, fresh, map(finish, fresh), target)
        else:
            target.extend(map(finish, head))
            target.extend(map(finish, map(prepare, rest)))
        if share:
            _fill(block, raw, todo, target, out)
    return tuple(out)
