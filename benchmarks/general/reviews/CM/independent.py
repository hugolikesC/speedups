"""A sliding aggregate competitor and a second level of shared range folds."""

from dataclasses import dataclass


@dataclass
class Work:
    lifts: int = 0
    joins: int = 0
    plan: int = 0
    leaves: int = 0
    headers: int = 0
    probes: int = 0
    roots: int = 0
    uses: int = 0
    avoided: int = 0
    peak: int = 0
    resets: int = 0
    moves: int = 0
    reads: int = 0


def _ops(work, lift, join):
    def read(x):
        work.lifts += 1
        return lift(x)

    def combine(x, y):
        work.joins += 1
        return join(x, y)
    return read, combine


def sliding(queue, lift, join, empty=None, *, work):
    """Two-stack aggregate queue. Reset on a reversal, gap or snapshot change."""
    read, combine = _ops(work, lift, join)
    front, back = [], []
    source = None
    for rows, a, b in queue:
        work.plan += 1
        if a == b:
            yield empty
            continue
        work.plan += 1
        if rows is source:
            work.plan += 3
            keep = (lo <= a) & (a < hi) & (hi <= b)
        else:
            keep = False
        if not keep:
            work.resets += 1
            front.clear()
            back.clear()
            source, lo, hi = rows, a, a
        while lo < a:
            if not front:
                while back:
                    x = back.pop()
                    work.moves += 1
                    if front:
                        work.reads += 1
                        x = combine(x, front[-1])
                    front.append(x)
            front.pop()
            lo += 1
        for i in range(hi, b):
            x = read(rows[i])
            tail = combine(tail, x) if back else x
            back.append(x)
        hi = b
        work.peak = max(work.peak, b - a)
        if front:
            work.reads += 1
            yield combine(front[-1], tail) if back else front[-1]
        else:
            yield tail


def _blocks(queue, work):
    """Reconstruct the original leaf partition and charge its operation model."""
    i = 0
    while i < len(queue):
        rows, p, f = queue[i]
        work.plan += 1
        j = i + 1
        if f - p >= 32:
            while j < min(i + 16, len(queue)):
                other, left, right = queue[j]
                work.plan += 1
                if other is not rows:
                    break
                work.plan += 3
                a, b = max(p, left), min(f, right)
                if a + 32 > b:
                    break
                p, f = a, b
                j += 1
        work.leaves += 1
        yield i, j, p, f
        i = j


def _order(queue, i, j, side, work):
    order = []
    for k in range(i, j):
        key = queue[k][side]
        at = len(order)
        while at:
            work.plan += 1
            prior = queue[order[at - 1]][side]
            if (prior >= key if side == 1 else prior <= key):
                break
            at -= 1
            work.plan += 1
        order.insert(at, k)
    return order


def _leaf(queue, block, core, read, combine, empty, work):
    i, j, pivot, fence = block
    rows = queue[i][0]
    if pivot == fence:
        yield empty
        return
    if core is None:
        acc = read(rows[pivot])
        end = pivot + 1
    else:
        start, end, acc = core
        for k in range(start - 1, pivot - 1, -1):
            acc = combine(read(rows[k]), acc)
    if j == i + 1:
        for k in range(end, fence):
            acc = combine(acc, read(rows[k]))
        yield acc
        return

    work.plan += 1 + 9 * (j - i)
    answer = [None] * (j - i)
    for t in _order(queue, i, j, 2, work):
        bound = queue[t][2]
        while end < bound:
            acc = combine(acc, read(rows[end]))
            end += 1
        answer[t - i] = acc
    start = pivot
    for t in _order(queue, i, j, 1, work):
        a = queue[t][1]
        if a == pivot:
            continue
        while start > a:
            start -= 1
            v = read(rows[start])
            prefix = v if start == pivot - 1 else combine(v, prefix)
        answer[t - i] = combine(prefix, answer[t - i])
        work.plan += 2
    yield from answer


def folded(queue, lift, join, empty=None, *, work, share=True):
    """Reuse one common central fold across up to sixteen original leaves."""
    read, combine = _ops(work, lift, join)
    stream = _blocks(queue, work)
    block = next(stream, None)
    while block is not None:
        i, j, p, f = block
        if not share or j - i < 16 or j == len(queue):
            yield from _leaf(queue, block, None, read, combine, empty, work)
            block = next(stream, None)
            continue
        rows = queue[i][0]
        pending = [block]
        block = None
        while len(pending) < 16 and j - i == 16 and j < len(queue):
            candidate = next(stream)
            k, stop, a, b = candidate
            work.probes += 1
            x, y = max(p, a), min(f, b)
            if (queue[k][0] is not rows) | (x + 32 > y):
                block = candidate
                break
            pending.append(candidate)
            i, j, p, f = k, stop, x, y
        work.headers += len(pending)
        work.peak = max(work.peak, len(pending))
        core = None
        if len(pending) > 1:
            work.roots += 1
            work.uses += len(pending)
            work.avoided += (len(pending) - 1) * (f - p)
            value = read(rows[p])
            for k in range(p + 1, f):
                value = combine(value, read(rows[k]))
            core = p, f, value
            del value
        for leaf in pending:
            yield from _leaf(queue, leaf, core, read, combine, empty, work)
        del pending, core
        if block is None:
            block = next(stream, None)


def lift(delta):
    return delta, min(0, delta), max(0, delta)


def join(x, y):
    return x[0] + y[0], min(x[1], x[0] + y[1]), max(x[2], x[0] + y[2])


def stock(queue):
    for rows, lo, hi in queue:
        net = low = high = 0
        for k in range(lo, hi):
            net += rows[k]
            low, high = min(low, net), max(high, net)
        yield (net, low, high) if lo < hi else None


def cases():
    rows = tuple((i * 73 + i // 7 + i // 41) % 23 - 11 for i in range(8192))
    def windows(n, width, stride):
        return [(rows, i * stride, width + i * stride) for i in range(n)]
    yield 'original-shape', windows(16, 512, 2)
    yield 'long', windows(128, 4096, 1)
    yield 'scrambled', [(rows, i * 71 % 128, 4096 + i * 47 % 128) for i in range(128)]
    yield 'short', windows(192, 31, 1)
    yield 'moving', windows(256, 96, 8)
    yield 'seams', [(rows, 96 * (i // 16) + i % 16,
                     96 * (i // 16) + 64 + i % 16) for i in range(128)]
    other = rows[::-1]
    yield 'versions', [(s, 0, 128) for _ in range(16) for s in (rows, other)]
    yield 'bridge', [(rows, 0, 32), (rows, 0, 4096), (rows, 32, 4096)]


def validate(queue, expected, read, combine, target=None):
    leaf, shared, stack = Work(), Work(), Work()
    plain = list(folded(queue, read, combine, share=False, work=leaf))
    reused = list(folded(queue, read, combine, work=shared))
    sliding_replies = list(sliding(queue, read, combine, work=stack))
    assert plain == reused == sliding_replies == expected
    assert leaf.plan == shared.plan
    assert leaf.leaves == shared.leaves
    assert leaf.lifts - shared.lifts == shared.avoided
    assert leaf.joins - shared.joins == shared.avoided - shared.uses + shared.roots
    if target is not None:
        actual, observed = target.measure(target.coalesce, queue, read, combine)
        assert actual == expected
        assert (observed.lifts, observed.joins, observed.overhead()) == (
            leaf.lifts, leaf.joins, leaf.plan)
    return leaf, shared, stack


def stress(target):
    from operator import add
    rows = bytes(range(193))
    other = bytes(bytearray(rows))
    assert rows == other and rows is not other

    def symbol(x):
        return bytes((x,))

    q = [(rows, 11*i % 41, 114 + 23*i % 60) for i in range(300)]
    mixed = [(other, 0, 60), (rows, 0, 0), (rows, 0, 32), (rows, 31, 62),
             (rows, 14, 92), (rows, 14, 92), (rows, 193, 193)]
    for n in (0, 1, 15, 16, 17, 31, 32, 33, 255, 256, 257, 300):
        for queue in (q[:n], q[:n] + mixed + q[:n][::-1]):
            expected = [s[a:b] if a != b else None for s, a, b in queue]
            validate(queue, expected, symbol, add, target)

    # Retain each reply through the other iterator's advances and destruction.
    paths = [folded, sliding]
    if target is not None:
        paths.append(target.coalesce)
    for method in paths:
        def feed(items):
            w = target.Work() if target is not None and method is target.coalesce else Work()
            return method(items, symbol, add, work=w)
        left, right = feed(q), feed(q[::-1])
        saved = []
        for pair, rev in zip(q, reversed(q)):
            for stream, (s, a, b) in ((left, pair), (right, rev)):
                reply = next(stream)
                assert reply == s[a:b]
                saved.append((reply, s[a:b]))
        assert list(left) == list(right) == []
        del left, right, stream
        assert all(reply == frozen for reply, frozen in saved)


def main(target=None):
    print('case replies direct(L/J) original(L/J/plan/leaves) shared(L/J/headers/probes/roots/uses/peak) '
          'sliding(L/J/tests/resets/moves/reads/peak)')
    for name, queue in cases():
        a, b, c = validate(queue, list(stock(queue)), lift, join, target)
        total = sum(y - x for _, x, y in queue)
        print(name, len(queue), total, total - sum(x < y for _, x, y in queue),
              '|', a.lifts, a.joins, a.plan, a.leaves,
              '|', b.lifts, b.joins, b.headers, b.probes, b.roots, b.uses, b.peak,
              '|', c.lifts, c.joins, c.plan, c.resets, c.moves, c.reads, c.peak)
    stress(target)
    print('Independent checks passed. Original module compared:', target is not None)


if __name__ == '__main__':
    main()
