"""Check ordered range reducers and test a cut shared only at endpoints."""

from importlib import util
from itertools import accumulate, combinations_with_replacement, product
import sys


def load(name, path):
    spec = util.spec_from_file_location(name, path)
    mod = util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def reference(kind, data, windows):
    out = []
    for a, b in windows:
        part = data[a:b]
        if kind == "queue":
            # Any mandatory idle time raises the offset of the entire schedule.
            work = idle = 0
            for release, duration in part:
                idle = max(idle, release - work)
                work += duration
            value = work, work + idle
        elif kind == "pressure":
            if not part:
                value = None
            else:
                # Pair each possible peak with the minimum at or after it.
                back = part[::-1]
                loss = max(x - y for x, y in zip(back, accumulate(back, min)))
                value = min(part), max(part), loss
        elif kind == "lines":
            lf = [i for i, char in enumerate(part) if char == "\n"]
            ends = [-1] + lf + [b - a]
            widths = [y - x - 1 for x, y in zip(ends, ends[1:])]
            value = len(lf), widths[0], widths[-1], max(widths)
        else:
            raise ValueError(kind)
        out.append(value)
    return tuple(out)


def exact(label, got, expected):
    if type(got) is not tuple or len(got) != len(expected):
        raise AssertionError((label, "outer tuple", got, expected))
    for index, (actual, wanted) in enumerate(zip(got, expected)):
        if wanted is None:
            if actual is not None:
                raise AssertionError((label, index, actual, wanted))
        elif (type(actual) is not tuple or actual != wanted
              or any(type(field) is not int for field in actual)):
            raise AssertionError((label, index, actual, wanted))


def cut_report(data, windows, scan, join, empty):
    """Demonstration for batches admitting a common cut. Return None otherwise."""
    starts, ends = [], []
    for a, b in windows:
        if a < b:
            starts.append(a)
            ends.append(b)
    if not starts:
        return (empty,) * len(windows)
    pivot = max(starts)
    if pivot > min(ends):
        return None
    # Preserve linear planning when the endpoint lists are already ordered.
    for keys in (starts, ends):
        if any(keys[i] < keys[i - 1] for i in range(1, len(keys))):
            keys.sort()

    left, right = {}, {}
    at = pivot
    for a in reversed(starts):
        if a != at:
            piece = scan(data, a, at)
            left[a] = piece if at == pivot else join(piece, left[at])
            at = a
    at = pivot
    for b in ends:
        if b != at:
            piece = scan(data, at, b)
            right[b] = piece if at == pivot else join(right[at], piece)
            at = b

    out = []
    for a, b in windows:
        if a == b:
            out.append(empty)
        elif a == pivot:
            out.append(right[b])
        elif b == pivot:
            out.append(left[a])
        else:
            out.append(join(left[a], right[b]))
    return tuple(out)


def kernels(proposal, kind):
    if kind == "queue":
        return proposal._queue_range, proposal._queue_join, (0, 0)
    if kind == "pressure":
        return proposal._pressure_range, proposal._pressure_join, None
    return proposal._line_range, proposal._line_join, (0, 0, 0, 0)


def counts(proposal, payload, expected, use_cut):
    # Pass counters to the unmodified dispatch helper. The test families take
    # its tree path and all text windows here exceed the short excerpt limit.
    kind, data, windows = payload
    scan, join, empty = kernels(proposal, kind)
    gaps, joins = [], 0

    def counted_scan(source, a, b):
        gaps.append((a, b))
        return scan(source, a, b)

    def counted_join(left, right):
        nonlocal joins
        joins += 1
        return join(left, right)

    if use_cut:
        got = cut_report(data, windows, counted_scan, counted_join, empty)
    else:
        got = proposal._batch(kind, data, windows, counted_scan, counted_join, empty)
    exact((kind, "counted", use_cut), got, expected)
    # Both families have every position as an endpoint and no hole.
    assert sorted(gaps) == [(i, i + 1) for i in range(len(data))]
    return joins


def small_cases():
    # Every multiset of four windows on five boundaries, including empties.
    # In the text case, the same logical boundaries straddle the excerpt limit.
    text = ("A" * 125 + "\r\n!", "B" * 129, "\n\n" + "C" * 128,
            "\0" * 31 + "\n" + "D" * 98 + "\n")
    grids = (("lines", "".join(text), tuple(accumulate(map(len, text), initial=0))),
             ("pressure", (9, -4, 13, -11), tuple(range(5))),
             ("queue", ((19, 0), (1, 4), (36, 2), (36, 9)), tuple(range(5))))
    for kind, data, edges in grids:
        yield "no-requests", (kind, data, ())
        yield "empty-data", (kind, data[:0], ((0, 0),) * 2)
        pairs = tuple(combinations_with_replacement(edges, 2))
        for index, (a, b, c, d) in enumerate(combinations_with_replacement(pairs, 4)):
            yield ("grid", index), (kind, data, (d, b, a, c))

    # All small wave shapes with shared, asymmetric arms and a duplicate.
    shared = ((2, 4), (0, 6), (1, 4), (2, 6), (2, 4), (0, 4), (1, 5))
    for index, values in enumerate(product((-5, 0, 7), repeat=6)):
        yield ("wave", index), ("pressure", values, shared)

    huge = 10**80
    mixed = ((1, 3), (0, 1), (4, 4), (1, 4), (0, 4), (1, 3), (0, 0))
    yield "big-queue", ("queue", ((huge, 0), (0, 2), (huge + 5, huge), (1, 0)), mixed)
    yield "big-pressure", ("pressure", (-huge, huge, 2, -huge - 1), mixed)
    yield "no-breaks", ("lines", "X" * 2049, ((0, 2049), (4, 1888), (1, 130), (4, 1888)))
    yield "only-breaks", ("lines", "\n" * 512, ((128, 257), (0, 256), (129, 512)))
    yield "boundary-line", ("lines", "p" * 400 + "\n\r" + "s" * 400,
                            ((300, 802), (0, 400), (400, 802), (0, 802), (8, 8)))


def adversaries():
    for m in range(2, 10):
        w = 1 << m
        trace = tuple((83 * i + 11 * i * i) % 137 - 65 for i in range(2 * w))
        sliding = tuple((i, i + w) for i in range(w + 1))
        yield "sliding", m, ("pressure", trace, sliding)
        # One extra suffix makes a previously shared sample disappear.
        prefixes = tuple((0, i) for i in range(1, w + 1)) + ((1, w),)
        yield "suffix", m, ("pressure", trace[:w], prefixes)
        if m == 8:
            jobs = tuple((7 * i + i % 4, (11 * i) % 9) for i in range(2 * w))
            yield "sliding", m, ("queue", jobs, sliding)
            text = "q" * 111 + "\n\n" + "r" * 268 + "\n" + "z" * 130
            yield "sliding", m, ("lines", text, sliding)


def main(original, proposal):
    retained = []
    cut_jobs = 0

    def check(label, payload):
        nonlocal cut_jobs
        kind, data, windows = payload
        expected = reference(kind, data, windows)
        replies = []
        for fn in (original.direct, proposal.improved):
            answer = fn(payload)
            exact((kind, label, fn.__name__), answer, expected)
            replies.append(answer)
        demo = cut_report(data, windows, *kernels(proposal, kind))
        if demo is not None:
            exact((kind, label, "cut"), demo, expected)
            cut_jobs += 1
            replies.append(demo)
        retained.append(((kind, label), expected, replies))
        return expected

    for label, payload in small_cases():
        check(label, payload)
    print("Small jobs", len(retained))
    print("family operation requests positions tree-joins cut-joins")
    for family, m, payload in adversaries():
        w = 1 << m
        expected = check((family, w), payload)
        observed = (counts(proposal, payload, expected, False),
                    counts(proposal, payload, expected, True))
        if family == "sliding":
            predicted = (w * (m + 1) - 1, 3 * w - 3)
        else:
            predicted = (m * w // 2 + m - 1, 2 * w - 3)
        assert observed == predicted, (family, m, observed, predicted)
        print(family, payload[0], len(payload[2]), len(payload[1]), *observed)
    for label, expected, replies in retained:
        for reply in replies:
            exact((label, "retained"), reply, expected)
    print("Jobs", len(retained), "eligible for cut", cut_jobs,
          "retained replies", sum(len(item[2]) for item in retained))
    print("All types, ordered answers and predicted counts agree.")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("Provide the original module and the improved module in that order.")
    main(load("original", sys.argv[1]), load("proposal", sys.argv[2]))
