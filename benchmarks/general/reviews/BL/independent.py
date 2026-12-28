"""Compare content memoization with packing verified periodic stretches."""

from dataclasses import dataclass
from itertools import product
from random import Random


@dataclass
class Work:
    lookups: int = 0      # source-to-table mappings
    refs: int = 0         # fragment references collected
    built: int = 0        # bytes in multi-term joins
    sliced: int = 0       # bytes in proper flat projections
    keys: int = 0         # input bytes submitted as content keys
    copied: int = 0       # logical source bytes sliced for those keys
    ops: int = 0          # dictionary operations excluding iteration
    order: int = 0        # interval comparisons
    periods: int = 0      # pairs of source bytes compared
    merged: int = 0       # long intervals grouped
    components: int = 0  # connected groups, including isolated requests
    folded: int = 0       # groups with verified period
    reads: int = 0        # offset cells
    writes: int = 0
    views: int = 0        # parent and result views
    joins: int = 0


def _build(src, table, a, b, w, offsets=None):
    parts = []
    size = 0
    for i in range(a, b):
        part = table[src[i]]
        if part:
            parts.append(part)
            size += len(part)
        if offsets is not None:
            offsets.append(size)
    w.lookups += b - a
    w.refs += len(parts)
    if offsets is not None:
        w.writes += len(offsets)
    if len(parts) < 2:
        return parts[0] if parts else b''
    w.joins += 1
    w.built += size
    return b''.join(parts)


class _Ordered:
    def __init__(self, key, w):
        self.key, self.w = key, w

    def __lt__(self, other):
        self.w.order += 1
        return self.key < other.key


def _period(src, lo, hi, w):
    # Screen candidates against 64 bytes, then verify one over the remainder.
    for p in range(1, 33):
        for j in range(lo + p, lo + 64):
            w.periods += 1
            if src[j] != src[j-p]:
                break
        else:
            for j in range(lo + 64, hi):
                w.periods += 1
                if src[j] != src[j-p]:
                    return 0
            return p
    return 0


def _component(src, table, rows, lo, hi, longest, cache, flat, fold, w):
    w.components += 1
    if len(rows) == 1:
        cache[rows[0]] = _build(src, table, lo, hi, w)
        return
    width = hi - lo
    p = 0
    if fold and width >= 128 and 2 * longest <= width:
        p = _period(src, lo, hi, w)
    if p:
        w.folded += 1
        width = longest + p - 1
    offsets = [0]
    payload = _build(src, table, lo, lo + width, w, offsets)
    if flat:
        slices = {}
    else:
        parent = memoryview(payload)
        w.views += 1
    for a, b in rows:
        start = (a-lo) % p if p else a-lo
        left, right = offsets[start], offsets[start + b-a]
        w.reads += 2
        if not flat:
            cache[a, b] = parent, left, right
        elif left == 0 and right == len(payload):
            cache[a, b] = payload
        else:
            w.ops += 1
            piece = slices.get((left, right))
            if piece is None:
                w.ops += 1
                piece = slices[left, right] = payload[left:right]
                w.sliced += right - left
            cache[a, b] = piece


def expand(src, table, windows, *, method='fold', flat=False):
    """Return (ordered views or bytes, Work) for a valid batch."""
    if method not in ('content', 'local', 'fold'):
        raise ValueError(method)
    cache = dict.fromkeys(windows)
    w = Work(ops=2*len(windows) + len(cache))
    content = {}
    long = []
    for a, b in cache:
        if a == b:
            cache[a, b] = b''
        elif b == a + 1:
            w.lookups += 1
            cache[a, b] = table[src[a]]
        elif method == 'content':
            key = src[a:b]
            w.keys += b-a
            if a or b < len(src):
                w.copied += b-a
            w.ops += 1
            answer = content.get(key)
            if answer is None:
                w.ops += 1
                answer = content[key] = _build(src, table, a, b, w)
            cache[a, b] = answer
        else:
            long.append((a, b))

    if long:
        long.sort(key=lambda pair: _Ordered(pair, w))
        rows = []
        for a, b in long:
            if rows and a >= hi:
                _component(src, table, rows, lo, hi, longest, cache, flat, method == 'fold', w)
                rows = []
            if not rows:
                lo, hi, longest = a, b, b-a
            hi = max(hi, b)
            longest = max(longest, b-a)
            rows.append((a, b))
        _component(src, table, rows, lo, hi, longest, cache, flat, method == 'fold', w)
        w.merged = len(long)

    if flat:
        return [cache[q] for q in windows], w
    answers = []
    for q in windows:
        part = cache[q]
        if isinstance(part, bytes):
            answers.append(memoryview(part))
        else:
            parent, left, right = part
            answers.append(parent[left:right])
    w.views += len(answers)
    return answers, w


def cases():
    # Kit IDs expand to ordered (aisle, shelf, bin, quantity) records.
    table = tuple(b''.join(bytes((i, j, i//4, 1)) for j in range(10 + 4*(i % 4)))
                  for i in range(255)) + (b'',)
    repeated = bytes(range(4)) * 256
    batch = [(i, i+16) for i in range(1009)]
    batch = batch[::2] + batch[1::2][::-1]
    yield 'kits', repeated, table, batch
    yield 'late-change', repeated[:-1] + b'\x04', table, batch
    rng = Random(1)
    src = bytes(rng.randrange(255) for _ in range(8192))
    yield 'varied', src[:1024], table, batch
    islands = [(1024*k + j, 1024*k + j+32) for j in range(32) for k in range(8)]
    yield 'islands', src, table, islands
    yield 'bridge', src, table, islands + [(0, 7231)]
    yield 'disjoint', src, table, [(i, i+16) for i in range(0, 8192, 16)]
    sparse = bytes([255])*128 + b'\x03' + bytes([255])*127
    yield 'one-part', sparse, table, [(i, 129+i) for i in range(128)]


def _run(src, table, windows, flat, target, report=False):
    expected = [b''.join(table[x] for x in src[a:b]) for a, b in windows]
    saved = []
    methods = [(expand, name) for name in ('content', 'local', 'fold')]
    if target:
        methods += [(target, name) for name in ('memo', 'packed', 'auto')]
    for fn, name in methods:
        got, w = fn(src, table, windows, flat=flat, method=name)
        assert got == expected, name
        if flat:
            assert all(type(x) is bytes for x in got)
        else:
            assert all(type(x) is memoryview and x.readonly and x.c_contiguous for x in got)
        if report:
            print(name, 'first backing', len(got[0] if flat else got[0].obj), w)
        if got:
            saved.append(got[-1])
            if not flat and len(got) > 1:
                got[0].release()
                assert got[1:] == expected[1:]
        del got
        fn(b'\x00', table, [(0, 1)], flat=flat, method=name)
    assert all(x == expected[-1] for x in saved)
    return sum(map(len, expected))


def verify(target=None):
    table = (b'', b'X', b'\0\xff', b'abc') * 64
    spans = [(i, j) for i in range(5) for j in range(i, 5)]
    for flat in (False, True):
        for batch in product(spans, repeat=3):
            _run(bytes(range(4)), table, batch, flat, target)
        _run(b'', table, [], flat, target)
        for p in (1, 3, 4, 31, 32, 33):
            src = b'pp' + (bytes(range(p)) * 160)[:157]
            batch = [(i, i+22) for i in range(2, 138)]
            batch += [(4, 4), (2, 3), (110, 123), (2, 24)]
            for variant in (src, src[:-1] + b'\xfe'):
                _run(variant, table, batch, flat, target)
        for name, src, table2, batch in cases():
            print(name, 'bytes' if flat else 'views', len(batch), 'requests')
            total = _run(src, table2, batch, flat, target, True)
            print('delivered', total)
    print('ok')


if __name__ == '__main__':
    verify()
