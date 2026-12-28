"""Check trusted trial and competitor modules against a scalar specification."""
from importlib.util import module_from_spec, spec_from_file_location
from sys import argv

from improved import improved, _centres


def load(name, path):
    spec = spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise ImportError(path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def scalar(payload):
    kind, spec, fields = payload
    if kind == "finish":
        pairs = sorted((t, i) for i, t in enumerate(spec))
        order = tuple(i for _, i in pairs)
    elif kind == "calendar":
        weekday, closed = spec
        days = []
        for i, flag in enumerate(closed):
            if weekday < 5 and not flag:
                days.append(i)
            weekday = (weekday + 1) % 7
        order = tuple(days)
    elif kind == "resize":
        width = len(fields[0]) if fields else 0
        order = tuple(((2 * i + 1) * width) // (2 * spec) for i in range(spec))
    else:
        order = spec
    projected = tuple(bytes(row[i] for i in order) for row in fields)
    if kind == "finish":
        return order, tuple(t for t, _ in pairs), projected
    if kind == "calendar":
        return order, projected
    return projected


def exact(got, expected):
    if type(got) is not type(expected):
        return False
    if type(expected) is tuple:
        return len(got) == len(expected) and all(exact(a, b) for a, b in zip(got, expected))
    return got == expected


def rows(width, count):
    return tuple(bytes((i * 71 + (i >> 8) * 53 + lane * (i + 19)) % 256
                       for i in range(width)) for lane in range(count))


def extras():
    for fields in ((), (b"",), (b"",) * 5):
        yield "resize", 0, fields
        yield "calendar", (6, b""), fields
        yield "finish", (), fields
        yield "picklist", (), fields
    yield "resize", 32, ()
    yield "picklist", (17, 1, 17), ()
    yield "finish", (3, 1, 1, 2), ()
    yield "calendar", (3, b"\0" * 13), ()
    for w in (1, 2, 15, 31, 255, 256, 257, 383, 384, 511, 512, 513, 1024, 4097):
        fields = rows(w, 4)
        for n in dict.fromkeys((0, 1, 2, 15, 16, 17, 63, 109, w, 2 * w, w // 2)):
            yield "resize", n, fields
        yield "picklist", (w - 1,), fields
        yield "picklist", (w - 1, 0, w - 1), fields
        yield "picklist", (w // 2,) * 65, fields
        yield "finish", tuple((i * 131) % 17 for i in range(w)), fields
        yield "finish", (4,) * w, fields
    for w, n in ((257, 385), (512, 768), (1024, 499), (768, 864),
                 (384, 576), (1536, 600), (1920, 1080), (6001, 75),
                 (1536, 1024), (1440, 960), (1920, 1000), (4096, 6144)):
        yield "resize", n, rows(w, 7)
    for w in (1, 6, 255, 256, 257, 518, 1025):
        fields = rows(w, 5)
        for day in range(7):
            closed = bytes(255 if i % 11 == 2 else 0 for i in range(w))
            yield "calendar", (day, closed), fields
        yield "calendar", (2, bytes([1]) * w), fields
        yield "calendar", (3, tuple(i % 101 != 0 for i in range(w))), fields

    fields = rows(1300, 9)
    for order in (
        tuple(range(1288, 0, -11)), tuple(range(1287, -1, -11)),
        tuple(range(100, 1290, 7)), tuple(range(1300)),
        (1, 3, 6, 7), (200, 271, 300, 263) * 100,
        (1190,) + tuple(range(165, 421)) * 4,
        (511,) + tuple(range(256)) * 4,
        tuple(range(128)) + (1299,) + tuple(range(512, 900)),
        (20, 30, 50) * 200 + tuple(range(1000, 500, -1)),
        (7, 8, 10) * 900 + (480,) * 100 + (101, 102) * 300,
    ):
        yield "picklist", order, fields

    # High-entropy orders, repeated words, partial batches and sparse reads.
    for lanes in (1, 2, 3, 4, 5, 7, 8, 9, 12, 15, 16):
        fields = rows(773, lanes)
        for n in (117, 607, 1800):
            yield "picklist", tuple(i * 347 % 773 for i in range(n)), fields
    fields = rows(4096, 16)
    for d in (2, 63, 255, 256, 257):
        basis = tuple((t * 1001 + 9) % 4096 for t in range(d))
        yield "picklist", tuple(basis[(i * 17 + i // d) % d] for i in range(4096)), fields
    # A cheap-looking prefix precedes a late 257th position and many more.
    yield "picklist", (1, 4000) * 1024 + tuple(i * 997 % 4096 for i in range(2048)), fields
    # Beyond a 16-bit position. Source windows need not be page aligned.
    wide = rows(66001, 4)
    yield "picklist", (65411, 65660, 65530, 65536) * 150, wide
    yield "picklist", (0, 66000, 65536, 11) * 100, wide


def centre_checks():
    tested = 0
    for width in (*range(1, 34), 255, 256, 257, 513, 1024, 65536, 65537):
        for size in (*range(1, 35), 63, 64, 127, 128, 257):
            expected = bytes(((2 * i + 1) * width // (2 * size)) % 256 for i in range(size))
            assert _centres(width, size, size) == expected, (width, size)
            tested += 1
    return tested


def main(trial_path, rival_path):
    trial = load("trial", trial_path)
    rival = load("rival", rival_path)
    methods = (trial.direct, trial.strong, trial.optimized, rival.competitor, improved)
    saved = []
    counts = dict(resize=0, finish=0, calendar=0, picklist=0)
    failures = []

    def check(label, payload):
        want = scalar(payload)
        counts[payload[0]] += 1
        for fn in methods:
            try:
                got = fn(payload)
                if not exact(got, want):
                    raise AssertionError("wrong value or type")
                saved.append((label, fn.__name__, got, want))
            except Exception as error:
                failures.append((label, fn.__name__, repr(error)))

    for seed in (1, 2):
        for kind, payload in trial.cases(seed).items():
            check((seed, kind), payload)
    for i, payload in enumerate(extras()):
        check(("extra", i, payload[0]), payload)
    for label, name, got, want in saved:
        if not exact(got, want):
            failures.append((label, name, "saved reply changed"))
    print("jobs", counts, "full saved replies", len(saved), "centre maps", centre_checks())
    if failures:
        for failure in failures:
            print("FAIL", failure)
        raise SystemExit(1)
    print("PASS")


if __name__ == "__main__":
    if len(argv) != 3:
        raise SystemExit("usage: check.py trial.py competitor.py")
    main(argv[1], argv[2])
