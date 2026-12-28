"""Differential tests and a cost model for offline byte range queries."""

import importlib.util
from itertools import product
import sys


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def reference(job):
    kind, data, font, requests = job
    result = []
    for token, a, b in requests:
        span = data[a:b]
        if kind == "stock":
            # Minimum stock immediately before each transaction, working backward.
            answer = 0
            for x in reversed(span):
                answer = max(0, answer + 128 - x)
        elif kind == "width":
            answer = sum(font[p][x] for p, x in zip(b"\0" + span, span))
        else:
            # A pair of values can occur in order exactly when their first
            # low and last high positions occur in that order.
            positions = [(v, span.find(v), span.rfind(v)) for v in set(span)]
            answer = max((high - low for low, first, _ in positions
                          for high, _, last in positions if first < last and high > low),
                         default=0)
        result.append((token, answer))
    return tuple(result)


def peel(job, direct, improved):
    """Demonstrate a bounded extra pass on a batch with cheap exceptions."""
    kind, data, config, requests = job
    if kind == "width":
        return None
    pivot = max((a for _, a, b in requests if a < b), default=0)
    early = tuple(q for q in requests if q[1] < q[2] < pivot)
    if not early or sum(b - a for _, a, b in early) > len(requests):
        return None
    shared = tuple(q for q in requests if not q[1] < q[2] < pivot)
    small = iter(direct((kind, data, config, early)))
    big = iter(improved((kind, data, config, shared)))
    return tuple(next(small) if a < b < pivot else next(big) for _, a, b in requests)


def verify(reply, expected, where):
    if type(reply) is not tuple or len(reply) != len(expected):
        raise AssertionError((where, "outer shape", type(reply), len(expected)))
    for i, (actual, want) in enumerate(zip(reply, expected)):
        if (type(actual) is not tuple or len(actual) != 2 or type(actual[0]) is not int
                or type(actual[1]) is not int or actual != want):
            raise AssertionError((where, "index", i, "expected", want, "actual", actual))


def tagged(spans):
    tokens = (-2, 0, -2, 1 << 70)
    return tuple((tokens[i % 4], a, b) for i, (a, b) in enumerate(spans))


def exhaustive():
    # Every subset of nonempty intervals, in one deterministic ordering.
    for n in range(4):
        bounds = [(a, b) for a in range(n) for b in range(a + 1, n + 1)]
        order = bounds[::2] + bounds[1::2][::-1]
        for word in product((0, 128, 255), repeat=n):
            data = bytes(word)
            for mask in range(1 << len(order)):
                batch = tagged(span for i, span in enumerate(order) if mask >> i & 1)
                yield data, batch


def presentations():
    yield b"", tagged([(0, 0)] * 7)
    for n in (7, 16, 33, 64, 129, 256):
        data = bytes((53 * j + 19) & 255 for j in range(n))
        p = n // 2
        left = [(a, p) for a in range(p)]
        right = [(p, b) for b in range(p + 1, n + 1)]
        core = left + [(p - 1, p + 1)] + right
        # Touching at the greatest start, with a bridge across that boundary.
        repeated = core + core[::-1] + [(0, 0), (p, p), (n, n)]
        yield data, tagged(repeated)
        # Same requests, but the added span forces the non-pivot path.
        yield data, tagged(repeated + [(0, 2), (n - 1, n)])
        yield data, tagged([(i, i + 1) for i in range(n)])
        yield data, tagged([(i, i + 1) for i in reversed(range(n))])
        yield data, tagged([(0, n)])
        yield data, tagged([(0, 1), (1, p), (1, p + 1), (n - 1, n)])


def exception_case(m, padding, width):
    n = 2 * (m + padding)
    p = n // 2 - 1
    data = b" " + b"\x80" * (p - 3) + b"\0\xff\0\xff" + b"\x80" * (n - p - 2)
    starts = [0] + [padding + i for i in range(1, m)]
    ends = [p + 2 + i for i in range(m - 1)] + [n]
    shared = tagged(zip(starts, ends))
    return data, shared, shared + ((-2, 0, width),)


def cover(a, b, left, right):
    # Count maximal dyadic subintervals, independently of bottom-up folding.
    if right <= a or b <= left:
        return 0
    if a <= left and right <= b:
        return 1
    mid = (left + right) // 2
    return cover(a, b, left, mid) + cover(a, b, mid, right)


def model(data, queries):
    m = len(queries) - 1
    cuts = sorted({v for _, a, b in queries for v in (a, b)})
    rank = {v: j for j, v in enumerate(cuts)}
    gaps = len(cuts) - 1
    if gaps != 2 * m or gaps & (gaps - 1):
        raise AssertionError("expected a complete tree of real gaps")
    selected = sum(cover(rank[a], rank[b], 0, gaps) for _, a, b in queries)
    joins = gaps - 1 + selected + len(queries)
    h = m.bit_length() - 1
    if joins != (m - 1) * h + 3 * m + 3:
        raise AssertionError(("join model", joins))
    width = queries[-1][2]
    print("rise model", m, "shared requests plus", width, "bytes in one exception",
          "scan bytes before/after/partition", 4, len(data), 4 + width, "tree joins", joins)


def main(original_path, proposed_path):
    direct = load("original", original_path).direct
    improved = load("proposed", proposed_path).improved
    font = tuple(bytes((29 + 3 * p + 17 * x + p * x) & 255 for x in range(256))
                 for p in range(256))
    saved = []

    def test(label, data, queries):
        for kind in ("rise", "stock", "width"):
            job = kind, data, font if kind == "width" else None, queries
            expected = reference(job)
            replies = (("direct", direct(job)), ("improved", improved(job)),
                       ("partition", peel(job, direct, improved)))
            for name, reply in replies:
                if name == "partition" and reply is None:
                    continue
                context = label, kind, name
                verify(reply, expected, context)
                saved.append((reply, expected, context))

    for group, cases in (("subsets", exhaustive()), ("presentations", presentations())):
        batches = requests = 0
        for data, queries in cases:
            batches += 1
            requests += len(queries)
            test((group, batches), data, queries)
        print(group, batches, "batches", requests, "requests per operation")

    for m, padding, width in ((4, 4, 2), (16, 496, 16), (32, 4064, 2)):
        data, base, augmented = exception_case(m, padding, width)
        test(("core", m), data, base)
        test(("exception", m), data, augmented)
        model(data, augmented)
    for reply, expected, context in saved:
        verify(reply, expected, ("retained", context))
    partitions = sum(c[2] == "partition" for _, _, c in saved)
    print("PASS", (len(saved) - partitions) // 2, "jobs per original and proposed method,",
          partitions, "partition checks,", len(saved), "saved batches rechecked")


if __name__ == "__main__":
    main(*sys.argv[1:])
