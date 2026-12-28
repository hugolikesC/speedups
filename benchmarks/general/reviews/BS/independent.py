"""Conditional vertical clearance queries. All indices and masks are exact ints."""

from dataclasses import dataclass
from functools import reduce
from itertools import accumulate, product
from operator import and_
from random import Random


@dataclass
class Work:
    source: int = 0
    operations: int = 0
    tests: int = 0
    scratch: int = 0
    reread: int = 0
    stored: int = 0
    fetched: int = 0
    directory: int = 0
    entries: int = 0


def scan(board, start, end, mask, w):
    for j in range(start, end):
        mask &= board[j]
        w.source += 1
        w.operations += 1
        w.tests += 1
        if not mask:
            break
    return mask


def extend(board, cache, start, step, count, w):
    """Return an unmasked AND. Every future request can have a different gate."""
    old = len(cache)
    if old >= count:
        w.fetched += 1
        return cache[count - 1]
    w.source += count - old
    w.stored += count - old
    if old:
        w.fetched += 1
        acc = cache[-1]
    else:
        acc = board[start]
        cache.append(acc)
        old = 1
    w.operations += count - old
    for j in range(old, count):
        acc &= board[start + step*j]
        cache.append(acc)
    return acc


def demand(board, h, edits):
    """Admit a block only on its second surviving request. No persistent state."""
    if h < 3 or len(edits) < 2:
        return baseline(board, h, edits, "scan")
    bands, out, w = {}, [], Work()
    for y, a, b, g in edits:
        d = (a ^ b) & g
        w.operations += 2
        w.tests += 1
        if not d:
            out.append(b)
            continue
        d &= board[y]
        w.source += 1
        w.operations += 1
        w.tests += 1
        if d:
            offset = y % h
            cut = y + h - offset
            item = bands.get(cut, False)
            w.directory += 1
            if item is False:
                bands[cut] = None
                w.directory += 1
                d = scan(board, y + 1, y + h, d, w)
            else:
                if item is None:
                    item = bands[cut] = ([], [])
                    w.directory += 1
                left, right = item
                length = h - 1 - offset
                if length:
                    d &= extend(board, left, cut - 1, -1, length, w)
                    w.operations += 1
                if offset:
                    w.tests += 1
                    if d:
                        d &= extend(board, right, cut, 1, offset, w)
                        w.operations += 1
        w.operations += 1
        out.append(b ^ d)
    w.entries = len(bands)
    return out, w


def local(board, h, edits):
    """Build two complete tables in native loops on the first live request."""
    bands, out, w = {}, [], Work()
    for y, a, b, g in edits:
        d = (a ^ b) & g
        w.operations += 2
        w.tests += 1
        if not d:
            out.append(b)
            continue
        off = y % h
        cut = y + h - off
        item = bands.get(cut)
        w.directory += 1
        if item is None:
            left = tuple(accumulate(reversed(board[cut-h:cut]), and_))
            right = tuple(accumulate(board[cut:cut+h-1], and_))
            item = bands[cut] = left, right
            count = len(left) + len(right)
            w.source += count
            w.scratch += count
            w.reread += count
            w.stored += count
            w.operations += count - 1 - bool(right)
            w.directory += 1
        d &= item[0][h-1-off]
        w.fetched += 1
        w.operations += 2
        if off:
            w.tests += 1
            if d:
                d &= item[1][off-1]
                w.fetched += 1
                w.operations += 1
        out.append(b ^ d)
    w.entries = len(bands)
    return out, w


def baseline(board, h, edits, mode):
    w, out, index = Work(), [], []
    if mode == "index":
        for base in range(0, len(board), h):
            block = board[base:base+h]
            n = len(block)
            # All suffixes and all prefixes. A partial final block is legal.
            index.append((tuple(accumulate(reversed(block), and_)),
                          tuple(accumulate(block, and_))))
            w.source += n
            w.scratch += n
            w.reread += 2*n
            w.operations += 2*(n-1)
            w.stored += 2*n
            w.directory += 1
        w.entries = len(index)
    for y, a, b, g in edits:
        d = (a ^ b) & g
        w.operations += 2
        if mode != "bulk":
            w.tests += 1
        if mode == "bulk" or d:
            if mode in ("bulk", "guard"):
                d = reduce(and_, board[y:y+h], d)
                w.source += h
                w.scratch += h
                w.reread += h
                w.operations += h
            elif mode == "scan":
                d = scan(board, y, y+h, d, w)
            else:
                assert mode == "index"
                block, offset = divmod(y, h)
                d &= index[block][0][h-offset-1]
                w.fetched += 1
                w.directory += 1
                w.operations += 1
                if offset:
                    w.tests += 1
                    if d:
                        d &= index[block+1][1][offset-1]
                        w.fetched += 1
                        w.directory += 1
                        w.operations += 1
            out.append(b ^ d)
            w.operations += 1
        else:
            out.append(b)
    return out, w


def oracle(board, h, edits):
    result = []
    for y, a, b, g in edits:
        blocked = 0
        for row in board[y:y+h]:
            blocked |= g & ~row
        use = g & ~blocked
        result.append((a & use) | (b & ~use))
    return result


def fixture(seed, kind):
    rng = Random(seed)
    h, width = 32, 128
    full = (1 << width) - 1
    board = [full ^ (1 << rng.randrange(width)) for _ in range(64*h)]
    starts = range(len(board) - h + 1)
    if kind == "cluster":
        bands = rng.sample(range(63), 6)
        live = [q*h + j for q in bands for j in rng.sample(range(h), 24)]
    elif kind == "dense":
        live = list(starts)
    elif kind == "scatter":
        live = [q*h + rng.randrange(h) for q in range(63)]
    else:
        assert kind == "second"
        live = [q*h+j for q in range(63) for j in (0, 2)]
    edits = []
    for y in live:
        b = rng.getrandbits(width)
        bit = 1 << rng.randrange(width)
        if kind == "second":
            board[y] |= bit
            board[y+1] &= ~bit
            edits.append((y, b ^ bit, b, bit))
        else:
            edits.append((y, b ^ (rng.getrandbits(width) | bit), b,
                          rng.getrandbits(width) | bit))
    if kind == "cluster":
        for _ in range(432):
            g = rng.getrandbits(width) | 1
            b = rng.getrandbits(width)
            edits.append((rng.choice(starts), b ^ (full ^ g), b, g))
    rng.shuffle(edits)
    return tuple(board), h, edits


def check(board, h, edits, report=False):
    expected = oracle(board, h, edits)
    saved = []
    for method in ("bulk", "guard", "scan", "index", "demand", "local"):
        if method == "demand":
            result, w = demand(board, h, edits)
        elif method == "local":
            result, w = local(board, h, edits)
        else:
            result, w = baseline(board, h, edits, method)
        assert type(result) is list and all(type(x) is int for x in result)
        assert result == expected, (method, h)
        saved.append(result)
        if report:
            print(method, *vars(w).values())
    edits.reverse()
    for solve in (demand, local):
        more, _ = solve(tuple(reversed(board)), h, edits)
        assert more == oracle(tuple(reversed(board)), h, edits)
    edits.clear()
    assert all(r == expected for r in saved)


def main():
    for board in product(range(2), repeat=4):
        for h in range(1, 5):
            edits = list(product(range(5-h), range(2), range(2), range(2)))
            check(board, h, edits * 3)
    check((), 1, [])
    check((1, 2, 4), 3, [(0, 5, 0, 7)])
    print("mode", *vars(Work()))
    for seed in (37, 811):
        for kind in ("cluster", "dense", "scatter", "second"):
            board, h, edits = fixture(seed, kind)
            print(seed, kind, len(edits), "ordered answers")
            check(board, h, edits, True)
    print("All checks passed.")


if __name__ == "__main__":
    main()
