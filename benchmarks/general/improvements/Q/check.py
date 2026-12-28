"""Compare complete histories on trusted, inspected source files."""

from importlib.util import module_from_spec, spec_from_file_location
from sys import argv

import improved


def load(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def oracle(payload):
    kind, groups, initial, edits = payload
    values = bytearray(initial)
    results = []
    for step in range(len(edits) + 1):
        if step:
            code, value = edits[step - 1]
            values[code] = value
        totals = [sum(group.translate(values)) for group in groups]
        if kind == "image":
            result = bytes((2 * s + len(g)) // (2 * len(g))
                           for s, g in zip(totals, groups))
        elif kind == "archive":
            offsets = [0]
            for s in totals:
                pages, remainder = divmod(s + 8, 16)
                offsets.append(offsets[-1] + 16 * (pages + bool(remainder)))
            result = tuple(offsets)
        else:
            result = tuple(sorted(enumerate(totals), key=lambda pair: (-pair[1], pair[0])))
        results.append(result)
    return tuple(results)


def exact(actual, expected):
    if type(actual) is not type(expected):
        raise AssertionError((type(actual), type(expected)))
    if type(expected) is tuple:
        if len(actual) != len(expected):
            raise AssertionError(("length", len(actual), len(expected)))
        for a, b in zip(actual, expected):
            exact(a, b)
    elif actual != expected:
        raise AssertionError((actual, expected))


def discovery(payload):
    """Model only bytes presented to count and deletion after initial output."""
    _, groups, initial, edits = payload
    table = bytearray(initial)
    distinct = set()
    seeded = set()
    for old in initial[:3]:
        if initial.count(old) == 255:
            seeded.add(next(i for i, v in enumerate(initial) if v != old))
            break
    seen = set()
    probes = [0] * 8
    leaves = set()
    n = sum(map(len, groups))
    cutoff = 256 * len(groups)
    frequencies = [0] * 32
    for group in groups:
        for byte in group:
            frequencies[byte // 8] += 1
    sizes = [sum(frequencies[i:i + 4]) for i in range(0, 32, 4)]
    visits = builds = 0
    for code, value in edits:
        if table[code] == value:
            continue
        table[code] = value
        distinct.add(code)
        if code in seen or code in seeded:
            continue
        seen.add(code)
        if len(seen) <= 8 or n < cutoff:
            visits += n
        else:
            band = code // 32
            if not probes[band]:
                builds += n
            probes[band] += 1
            if probes[band] <= 4 or sizes[band] < cutoff:
                visits += sizes[band]
            else:
                part = code // 8
                if part not in leaves:
                    builds += sizes[band]
                    leaves.add(part)
                visits += frequencies[part]
    print(" new codes", len(distinct), "packed rival counts", n * len(distinct),
          "proposed counts", visits, "filter reads", builds,
          "combined", visits + builds)


def extras():
    blank = bytes(256)
    white = bytes([255]) * 256
    one = bytes([1]) * 256
    yield "thumbnail example", ("image", (b"AABB", b"ABB"), blank, ((65, 255),))
    for kind, table in (("image", blank), ("archive", one), ("services", blank)):
        yield kind + " no rows", (kind, (), table, ((0, 1), (0, 1)))
        yield kind + " untouched", (kind, (b"a", b"a", b"bb"), table, ())

    # Mixed power-of-two and other sizes, ties at half, decreasing edits,
    # multiple 4368-byte chunks, full output range and absent codes.
    lengths = (1, 2, 3, 4, 5, 6, 7, 15, 16, 17, 255, 256, 257, 258,
               4367, 4368, 4369, 8737)
    tiles = tuple(bytes([0, 1]) * (n // 2) + bytes(n % 2) for n in lengths)
    yield "mixed", ("image", tiles, b"\xff\xfe" + bytes(254),
                    ((0, 0), (1, 1), (0, 2), (1, 0), (2, 0), (0, 255), (1, 255)))
    yield "sum boundary", ("image", (bytes(4368), bytes(4369), bytes(8736)),
                           b"\xff\x01" + bytes(254), ((0, 0), (0, 255)))
    for d in (1, 3, 6, 256, 257, 4095, 65521):
        yield f"tile {d}", ("image", (bytes(d), bytes([1]) * d), white,
                            ((0, 0), (1, 0), (0, 254), (0, 255), (1, 255)))
    yield "padding", ("archive", (b"", b"ab", b"a" * 8, b"b" * 16, b"a" * 257), one,
                      ((97, 2), (98, 1), (97, 255), (98, 255), (97, 1), (97, 1)))
    for n in (63, 64, 65, 129):
        rows = tuple(bytes([i % 3]) * (i % 13) for i in range(n))
        yield f"prefix {n}", ("archive", rows, white,
                              ((0, 1), (2, 1), (1, 3), (2, 255), (0, 255)))
    ties = (b"", bytes(255), bytes(256), b"", bytes(65535), bytes(65536), b"a" * 256)
    yield "ties", ("services", ties, b"\x01\x00" * 128,
                   ((0, 0), (97, 0), (97, 1), (0, 1), (99, 0)))
    yield "all empty", ("services", (b"", b""), blank, ((4, 1), (4, 0)))
    # A single exception in an otherwise constant table can be first or last.
    for kind, base, odd, index in (("image", 255, 0, 0), ("services", 0, 1, 1),
                                   ("archive", 1, 255, 255)):
        table = bytearray([base]) * 256
        table[index] = odd
        sample = (bytes(range(256)), bytes([index]) * 17, b"abc")
        yield kind + " one exception", (kind, sample, bytes(table),
                                        ((index, base), (index, odd), (index, odd)))
    # Near-rounding boundaries across every intensity, on mixed tile sizes.
    samples = tuple(bytes([0]) * (n // 2) + bytes([1]) * ((n + 1) // 2)
                    for n in range(1, 18))
    changes = tuple((i % 2, i) for i in range(256))
    yield "rounding sweep", ("image", samples, blank, changes)
    # First eight requests touch absent codes. The next 32 all hit one band.
    hot = (bytes(range(32)) * 16, bytes(reversed(range(32))) * 16)
    skew = tuple((i, 1) for i in range(32, 40)) + tuple((i, 1) for i in range(32))
    yield "hot band", ("services", hot, blank, skew)
    tiny = tuple(g[:255] + b"\xff" for g in hot)
    yield "cutoff loss", ("services", tiny, blank, skew)
    # Every band touched, all byte values, and repeated visits in reverse.
    rows = (bytes(range(256)) * 2, bytes(reversed(range(256))) * 2, b"", bytes(512))
    wave = tuple(((17 * i) % 256, 1) for i in range(256))
    undo = tuple((i, 0) for i, _ in reversed(wave))
    yield "all codes", ("services", rows, blank, wave + undo)
    # Cross a band boundary with non-binary changes.
    churn = tuple((i, (i + 1) % 255 + 1) for i in range(40))
    small = (b"abc", b"def", b"\x00\x01") * 3
    yield "short groups", ("archive", small, one, churn)
    yield "wide image", ("image", (bytes(range(256)) * 2, bytes(355), b"q" * 333),
                         bytes(range(256)), churn)
    yield "wide archive", ("archive", rows, one, churn)


def main(trial_path, rival_path):
    trial = load("trial", trial_path)
    rival = load("rival", rival_path)
    methods = (trial.direct, trial.strong, trial.optimized,
               rival.competitor, improved.improved)
    saved = []
    total = 0

    def check(label, job):
        nonlocal total
        expected = oracle(job)
        for method in methods:
            result = method(job)
            try:
                exact(result, expected)
            except AssertionError as error:
                raise AssertionError((label, method.__name__, error)) from error
            saved.append((result, expected))
        total += len(expected)

    for seed in (1, 2):
        for label, job in trial.cases(seed).items():
            print(seed, label, end="")
            discovery(job)
            check(label, job)
    for label, job in extras():
        if label in ("hot band", "all codes", "cutoff loss"):
            print(label, end="")
            discovery(job)
        check(label, job)
    for result, expected in saved:
        exact(result, expected)
    print(len(saved) // len(methods), "jobs,", total, "replies per method,",
          len(methods), "methods. Types, values and retained replies agree.")


if __name__ == "__main__":
    main(*argv[1:])
