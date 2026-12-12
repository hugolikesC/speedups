"""Exact top-k binary dot products using one row-ID bitmap per coordinate."""
from itertools import combinations
from operator import index, itemgetter
from platform import machine, python_version
from random import Random
from statistics import median
from time import perf_counter_ns

if __package__:
    from .binary import BinaryIndex
else:
    from binary import BinaryIndex


# Translate a selected bit from each row byte into an ASCII binary digit.
_BITS = [bytes(48 + ((v >> b) & 1) for v in range(256)) for b in range(8)]


class _Tiles(dict):
    """Transpose eight columns on demand, swapping row and column index bits."""
    def __init__(self, rows, d):
        self.width = (d + 7) // 8
        self.data = b"".join(_checked(r, d).to_bytes(self.width, "little") for r in rows)
        self.n = len(self.data) // self.width
        blocks = (self.n + 7) // 8
        self.swaps = [(7, int.from_bytes(b"\xaa\x00" * (4 * blocks), "little")),
                      (14, int.from_bytes(b"\xcc\xcc\x00\x00" * (2 * blocks), "little")),
                      (28, int.from_bytes((b"\xf0" * 4 + bytes(4)) * blocks, "little"))]

    def single(self, j):
        # Sparse queries often need only one column from a whole byte.
        if j not in self:
            data = self.data[j // 8::self.width]
            self[j] = int(data.translate(_BITS[j % 8]), 2)
        return self[j]

    def __missing__(self, j):
        # Row 0 gets the highest real bit so bit_length breaks ties cheaply.
        chunk = self.data[j // 8 - self.width::-self.width]
        word = int.from_bytes(chunk, "little")
        for shift, mask in self.swaps:
            diff = (word ^ (word >> shift)) & mask
            word ^= diff ^ (diff << shift)
        raw = word.to_bytes((self.n + 7) // 8 * 8, "little")
        start = j - j % 8
        for b in range(8):
            self[start + b] = int.from_bytes(raw[b::8], "little")
        return self[j]


def _checked(mask, d):
    mask = index(mask)
    if mask < 0 or mask.bit_length() > d:
        raise ValueError("mask out of range")
    return mask


def _ones(bits):
    while bits:
        p = bits.bit_length() - 1
        yield p
        bits ^= 1 << p


def _planes(level):
    """Compress three same-weight columns into a parity and a carry."""
    while level:
        parity, carry = level[0], []
        for j in range(1, len(level) - 1, 2):
            a, b = level[j], level[j + 1]
            ab = a ^ b
            carry.append((a & b) | (parity & ab))
            parity ^= ab
        if len(level) % 2 == 0:
            carry.append(parity & level[-1])
            parity ^= level[-1]
        yield parity
        level = carry


class Columns:
    """Exact binary dot search. Row i uses bit n-1-i in every column.

    Pass lazy=False to transpose the full matrix and discard the row bytes.
    """
    def __init__(self, rows, d, lazy=True):
        self.d = index(d)
        if self.d <= 0:
            raise ValueError("dimension must be positive")
        cache = _Tiles(rows, self.d)
        self.n = cache.n
        self.all_rows = (1 << self.n) - 1
        self.cols = cache if lazy else [cache[j] for j in range(self.d)]
        self._single = cache.single if lazy else self.cols.__getitem__

    def search(self, q, k=10):
        """Return (row ID, integer overlap) pairs, earlier ID first on ties."""
        q, k = _checked(q, self.d), index(k)
        if k < 0:
            raise ValueError("negative k")
        k = min(k, self.n)
        if not k:
            return []
        if not q:
            return [(i, 0) for i in range(k)]
        # A density heuristic changes only the cost of decoding the columns.
        if q.bit_count() * 6 > q.bit_length():
            words = [self.cols[j] for j, digit in enumerate(bin(q)[:1:-1]) if digit == "1"]
        else:
            words = [self._single(j) for j in _ones(q)]
        counts = list(_planes(words))
        # Split on the most significant remaining bit. Visit ones first.
        stack, out = [(len(counts), self.all_rows, 0)], []
        while stack:
            j, rows, score = stack.pop()
            while j:
                j -= 1
                high = rows & counts[j]
                if high:
                    if high != rows:
                        stack.append((j, rows ^ high, score))
                    rows = high
                    score |= 1 << j
            while rows:
                bit = rows.bit_length() - 1
                out.append((self.n - 1 - bit, score))
                if len(out) == k:
                    return out
                rows ^= 1 << bit


class _Postings:
    """For short queries, find multiple matches via posting-set intersections."""
    def __init__(self, rows, d):
        self.rows = tuple(_checked(row, d) for row in rows)
        ids = [[] for _ in range(d)]
        for i, row in enumerate(self.rows):
            for j in _ones(row):
                ids[j].append(i)
        self.ids = ids
        self.groups = list(map(set, ids))

    def search(self, q, k=10):
        q = _checked(q, len(self.ids))
        js = list(_ones(q))
        k = min(index(k), len(self.rows))
        if k < 0:
            raise ValueError("negative k")
        multiple = set()
        for a, b in combinations(js, 2):
            multiple |= self.groups[a] & self.groups[b]
        best = sorted((-(q & self.rows[i]).bit_count(), i) for i in multiple)
        out = [(i, -s) for s, i in best[:k]]
        if len(out) < k:
            # A singleton past the first k of its list already loses to k earlier IDs.
            singles = sorted(i for j in js for i in self.ids[j][:k] if i not in multiple)
            out.extend((i, 1) for i in singles[:k-len(out)])
        if len(out) < k:
            seen = {i for i, _ in out}
            zeros = [i for i in range(k) if i not in seen]
            out.extend((i, 0) for i in zeros[:k-len(out)])
        return out


def direct(rows, d):
    """Use valid masks as supplied. Later zeroes cannot enter the first k."""
    def search(q, k):
        hits = [(i, m.bit_count()) for i, r in enumerate(rows) if (m := r & q) or i < k]
        hits.sort(key=itemgetter(1), reverse=True)
        return hits[:k]
    return search


def scan(rows, d):
    obj = BinaryIndex(rows, dimension=d)
    return lambda q, k: obj.search(q, k, "dot")


def oracle(rows, q, k):
    # Directly read each queried coordinate, independent of index bit iteration.
    coords = [j for j, digit in enumerate(bin(q)[:1:-1]) if digit == "1"]
    result = [(i, sum((r >> j) & 1 for j in coords)) for i, r in enumerate(rows)]
    return sorted(result, key=lambda pair: -pair[1])[:k]


def check():
    rng, nchecks = Random(5118), 0
    for d in (1, 5, 8, 9, 62, 129, 513):
        for n in (0, 1, 7, 8, 9, 31, 129):
            full = (1 << d) - 1
            rows = ([0, 1, full, full] + [rng.getrandbits(d) for _ in range(n)])[:n]
            methods = (direct(rows, d), scan(rows, d), Columns(rows, d).search,
                       Columns(rows, d, False).search, _Postings(rows, d).search)
            for q in (0, 1 << (d - 1), full, 1, rng.getrandbits(d)):
                expected = oracle(rows, q, n)
                for k in (0, 1, 3, 10, n + 1):
                    for method in (methods if q.bit_count() <= 8 else methods[:-1]):
                        assert method(q, k) == expected[:k]
                    nchecks += 1
    print(nchecks, "rankings matched, including postings for short queries")


def data(kind, n, d):
    rng = Random(91487)
    if kind == "rare":
        def labels(k):
            return sum(1 << j for j in rng.sample(range(d), k))
        return [labels(6) for _ in range(n)], [labels(2) for _ in range(24)]
    if kind == "tags":
        # Records have a topical label plus several independent attributes.
        def draw(count):
            tags = [rng.randrange(128)] + rng.sample(range(128, d), count - 1)
            return sum(1 << j for j in tags)
        return ([draw(rng.randint(5, 21)) for _ in range(n)],
                [draw(rng.randint(2, 6)) for _ in range(24)])
    if kind == "codes":
        centers = [rng.getrandbits(d) for _ in range(64)]
        def code():
            return rng.choice(centers) ^ (rng.getrandbits(d) & rng.getrandbits(d))
        return [code() for _ in range(n)], [code() for _ in range(24)]
    return [rng.getrandbits(d) for _ in range(n)], [rng.getrandbits(d) for _ in range(24)]


def benchmark(kind, n, d):
    rows, qs = data(kind, n, d)
    # Stable full sorting, with explicit binary digit counts for all row scores.
    expect = [sorted(((i, bin(r & q).count("1")) for i, r in enumerate(rows)),
                     key=lambda x: -x[1])[:10] for q in qs]
    builders = {"direct": direct, "packed": scan,
                "eager": lambda r, w: Columns(r, w, lazy=False).search,
                "lazy": lambda r, w: Columns(r, w).search}
    if kind in ("tags", "rare"):
        builders["postings"] = lambda r, w: _Postings(r, w).search
    results = {name: [] for name in builders}
    rng, order = Random(125), list(builders)
    for _ in range(5):
        rng.shuffle(order)
        for name in order:
            start = perf_counter_ns()
            search = builders[name](rows, d)
            built = perf_counter_ns()
            got = [search(q, 10) for q in qs[:12]]
            stop = perf_counter_ns()
            fresh = [search(q, 10) for q in qs[12:]]
            end = perf_counter_ns()
            assert got + fresh == expect, (kind, name, "fresh")
            warm = perf_counter_ns()
            again = [[search(q, 10) for q in qs] for _ in range(2)]
            elapsed = perf_counter_ns() - warm
            assert again == [expect, expect], (kind, name, "warm")
            results[name].append(((built-start)/1e6, (stop-start)/1e6,
                                  (end-stop)/12e3, elapsed/2e3/len(qs)))
            del search, got, fresh, again
    print(kind, n, "x", d, "  build ms   build + 12 ms   next us/q   warm us/q")
    for name, samples in results.items():
        build, batch, fresh, warm = map(median, zip(*samples))
        print(f"  {name:<10} {build:10.3f} {batch:14.3f} {fresh:12.2f} {warm:12.2f}")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions for correctness checks")
    print("Python", python_version(), machine(), "k=10, randomized five-round medians")
    check()
    benchmark("tags", 8192, 2048)
    benchmark("codes", 4096, 128)
    benchmark("codes", 128, 128)
    benchmark("random", 4096, 128)
    benchmark("random", 4096, 1024)
    benchmark("random", 128, 1024)
    benchmark("rare", 4096, 8192)
