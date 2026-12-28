"""Full differential checks on reviewed implementations and structural edges."""

from importlib.util import module_from_spec, spec_from_file_location
import sys

from improved import improved


def load(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def same(reply, expected):
    return (type(reply) is tuple and reply == expected and
            all(type(row) is tuple and all(type(v) is int for v in row) for row in reply))


def work(payload):
    tag, sources, requests = payload
    longest = {}
    for i, n in requests:
        longest[i] = max(n, longest.get(i, 0))
    total = sum(n for _, n in requests)
    unique = sum(n for _, n in set(requests))
    maximum = sum(longest.values())
    keys = {i: (tuple(c == 9 for c in sources[i][:n]) if tag == "columns" else sources[i])
            for i, n in longest.items()}
    horizons = {}
    for i, n in longest.items():
        horizons[keys[i]] = max(horizons.get(keys[i], 0), n)
    shared = sum(horizons.values())
    worst = max(longest.values(), default=0) * len(requests)
    # The full length slice of a tuple needs no copied positions.
    repeated = sum(n for i, n in requests if n < longest[i])
    rival = repeated if worst <= 16384 else unique - maximum
    if worst <= 4096:
        current = sum(n for i, n in requests if n < horizons[keys[i]])
    else:
        current = sum(n for _, n in {(keys[i], n) for i, n in requests}) - shared
    detail = ""
    if tag == "columns":
        layouts = {tuple(c == 9 for c in sources[i][:n]) for i, n in longest.items()}
        expanded = 0
        for row in layouts:
            if len(row) >= 24 and 0 < 4 * sum(row) <= len(row):
                pos = 0
                for tab in row:
                    pos += (8 - pos % 8) if tab else 1
                expanded += pos
        detail = f"layout_positions={sum(map(len, layouts))} expanded_cells={expanded}"
    elif tag == "line":
        packed = 0
        for (y, end, w), n in horizons.items():
            signed = -128 <= min(y, end) <= max(y, end) <= 127
            unsigned = 0 <= min(y, end) <= max(y, end) <= 255
            if n > 1 and y != end and w * n <= 65536 and (signed or unsigned):
                packed += n
        detail = f"packed_samples={packed}"
    return (f"requests={len(requests)} unique={len(set(requests))} active={len(longest)} "
            f"positions={total}/{unique}/{maximum}/{shared} "
            f"shorter_copies={rival}/{current} {detail}")


def edges():
    for tag in ("columns", "inventory", "line"):
        yield "empty-" + tag, (tag, (), ())

    lines = (b"", b" " * 81, b"1234567\t\t" * 8, b"\t" * 62, b"A\t   \t~\t" * 9,
             b"ab cdE! \t" * 8, b"X" * 7 + b"\t" + b" " * 15, b"\tA" * 12)
    asks = tuple((i, n) for n in range(82) for i, text in enumerate(lines) if n <= len(text))
    yield "all-text-cuts", ("columns", lines, asks + asks[::-1])

    plans = (
        (0, 0, (0, 1, -1, 0, -5, 1, 0)),
        (3, 8, (9, -9, 8, -7, 4, 3, -5)),
        (2, 10, (0,) * 7),
        (50, 10**9, (3, -1, 2, -3, 4, -1, -3)),
        (280, 300, (-3, 1, -2, 3, -4, 1, 3)),
        (0, 720, (-6, 2, 5, 4, -2, -1, 2)),
        (10**30, 10**31, (10**27, -10**27, -1, 0, 1, 3, 0)),
        (10, 700, (-11, 13, 11, -9, 0, -1, -3)),
    )
    lengths = (1, 0, 2, 6, 7, 8, 13, 14, 19, 48, 98, 104, 105, 106, 111, 703, 2106, 105)
    yield "week-cuts", ("inventory", plans,
                        tuple((i, n) for n in lengths for i in range(len(plans))))
    yield "long-drift", ("inventory", (plans[3],), ((0, 700), (0, 420), (0, 250), (0, 420)))

    slopes = ((-128, 127), (127, -128), (-128, -127), (2, -1), (-5, 0), (127, 127),
              (0, 1), (0, -1), (-129, 130), (255, 0), (17, 255), (10**30, -(10**40)))
    for w in (1, 2, 3, 4, 7, 11, 16, 29, 65, 127, 128, 255, 256, 257, 512, 1025, 10**50):
        lengths = (1, 0, 2, min(256, w + 1), min(67, w), min(1026, w + 1))
        sources = tuple((y, end, w) for y, end in slopes)
        queries = tuple((i, n) for n in lengths for i in range(len(slopes)))
        yield f"rounding-{w}", ("line", sources, queries)
    # Above the endpoint the unused lanes of the short descending line
    # would become negative. Only its two requested lanes may survive.
    yield "mixed-axes", ("line", ((127, -128, 1), (-51, 63, 255), (1, 2, 256)),
                         ((1, 0), (0, 2), (2, 256), (1, 256), (0, 1), (2, 257)))
    yield "sparse", ("columns", (b"f\t" * 500,) * 3000,
                     ((2988, 950), (2988, 1), (10, 0), (2988, 769), (14, 8), (2988, 769)))
    yield "all-zero", ("inventory", plans, ((0, 0), (6, 0)))
    yield "varying-alias", ("line", ((0, 19, 4095),) * 4,
                            ((3, 77), (1, 79), (2, 31), (3, 77)))
    yield "one-length", ("inventory", (plans[0],) * 5, ((0, 0), (1, 72), (3, 72)))
    yield "tab-stop", ("columns", (b"1234567\t" * 20, b"\t\t     \t" * 20,
                                   b" abc\tdef" * 20, b"\t   " * 40),
                       tuple((i, n) for i in range(4) for n in range(161)))
    yield "alias-small", ("line", ((-7, 4, 23),) * 3, ((2, 6), (0, 1), (1, 0), (2, 4)))
    yield "alias-sparse", ("inventory", (plans[3],) * 100,
                           ((1, 330), (91, 1800), (1, 81), (2, 330), (6, 81)))
    queries = tuple((i, n) for i in range(24) for n in (50, 100, 150, 200))
    labels = tuple((bytes([65 + i]) * 9 + b"\t") * 20 for i in range(24))
    yield "alias-columns", ("columns", labels, queries)
    yield "alias-inventory", ("inventory", (plans[3],) * 24, queries)
    yield "alias-line", ("line", ((-15, 122, 211),) * 24, queries)
    # Almost eight visual cells per input byte with no common layouts.
    text = tuple(b"\t" * i + b" " + b"\t" * (319 - i) for i in range(24))
    yield "adversarial", ("columns", text, tuple((i, 320) for i in range(len(text))))


def main():
    if len(sys.argv) != 3:
        raise SystemExit("usage: check.py trial.py competitor.py")
    original = load("program", sys.argv[1])
    rival = load("rival", sys.argv[2])
    methods = (original.direct, original.strong, original.optimized, rival.competitor, improved)
    retained = []
    failures = []
    jobs = list(edges())
    for seed in (1, 2):
        jobs.extend((f"seed={seed} {name}", payload) for name, payload in original.cases(seed).items())
    requests = 0
    for name, payload in jobs:
        requests += len(payload[2])
        expected = original.direct(payload)
        if name.startswith(("seed=", "alias-")) or name in ("sparse", "adversarial", "long-drift"):
            print(name, work(payload))
        for fn in methods:
            try:
                reply = fn(payload)
            except Exception as exc:
                failures.append((name, fn.__name__, repr(exc)))
                continue
            if not same(reply, expected):
                failures.append((name, fn.__name__, "wrong values or types"))
            else:
                retained.append((name, fn.__name__, reply, expected))
    for name, fn, reply, expected in retained:
        if not same(reply, expected):
            failures.append((name, fn, "saved result changed"))
    print(f"jobs={len(jobs)} requests={requests} methods={len(methods)}",
          f"saved={len(retained)} failures={len(failures)}")
    if failures:
        raise AssertionError(failures)


if __name__ == "__main__":
    main()
