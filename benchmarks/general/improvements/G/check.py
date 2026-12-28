"""Compare complete replies and count work without measuring elapsed time."""

import importlib.util
import itertools
import sys
from struct import Struct

import improved


def load(name, source):
    spec = importlib.util.spec_from_file_location(name, source)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def same(actual, expected):
    if type(actual) is not type(expected):
        return False
    if type(expected) is tuple:
        return len(actual) == len(expected) and all(
            same(x, y) for x, y in zip(actual, expected)
        )
    return actual == expected


def canonical(payload):
    _, rows, requests = payload
    for a, b in requests:
        lo, hi, _ = slice(a, b).indices(len(rows))
        yield (lo, hi) if lo < hi else (0, 0)


def verify(name, payload, trial, rival):
    expected = trial.direct(payload)
    assert type(expected) is tuple and len(expected) == len(payload[2]), name
    for fn in (trial.strong, trial.optimized, rival.competitor, improved.improved):
        answer = fn(payload)
        assert same(answer, expected), (name, fn.__name__)
    # Each normalized request should use one result tuple within this call.
    saved = {}
    for key, item in zip(canonical(payload), answer):
        assert saved.setdefault(key, item) is item, (name, key)
    return expected


class Meter:
    def __init__(self, converter, layout):
        self.converter = converter
        self.layout = layout
        self.rows = self.batches = self.bytes = 0

    def __call__(self, row):
        self.rows += 1
        return self.converter(row)

    def iter_unpack(self, data):
        self.batches += 1
        self.bytes += len(data)
        self.rows += len(data) // self.layout.size
        return self.layout.iter_unpack(data)


def measure(name, payload, trial, rival):
    expected = verify(name, payload, trial, rival)
    kind, rows, requests = payload
    layout = Struct("<IhhhH") if kind == "packets" else None
    counts = []
    for fn in (trial._control, trial.map_ranges, rival.map_slices, improved.map_windows):
        meter = Meter(trial._converter(kind), layout)
        if fn is improved.map_windows and layout:
            answer = fn(meter, rows, requests, meter)
        else:
            answer = fn(meter, rows, requests)
        assert same(answer, expected), (name, fn.__name__, "instrumented")
        counts.append(meter.rows)

    windows = [(a, b) for a, b in canonical(payload) if a < b]
    unique = set(windows)
    covered, interior = set(), set()
    for a, b in unique:
        covered.update(range(a, b))
        interior.update(range(a + 1, b))

    # A proper subrange has a boundary crossed by another window.
    def partial_slots(keys):
        return sum(b - a for a, b in keys if a in interior or b in interior)

    demand = sum(map(len, expected))
    distinct = len({rows[i] for i in covered})
    assert counts[1] == len(covered)
    assert counts[-1] in (distinct, len(covered))
    if len(windows) == len(requests):
        assert counts[-1] <= counts[-2]
    print(f"{name} q={len(requests)} m={len(unique)} distinct={distinct} "
          f"rows={(demand, *counts)} partial={partial_slots(windows)}"
          f"->{partial_slots(unique)} batch={meter.batches} bytes={meter.bytes}")


def examples():
    # Multiple consumers request the same subwindows using different bounds.
    rows = tuple(f"\tkey {i}\tline" for i in range(128))
    requests = ((None, None), (8, 120), (-120, -8), (32, 96), (0, -8)) * 24
    yield "aliases", ("tabs", rows, requests)

    labels = rows[:16] + ("\tstatus\tready",) * 96 + rows[-16:]
    yield "repeated interior", ("tabs", labels, ((0, 96), (32, 128), (16, 112)))

    # Unique records at regular boundaries hide a common default value.
    striped = tuple(f"\theader\t{i}" if i % 8 == 0 else "\tdefault"
                    for i in range(256))
    yield "striped", ("tabs", striped, ((0, 192), (96, 256)))

    # Most values occur once but the edge components are uniform.
    mixed = (0,) * 48 + tuple(range(1, 513)) + (0,) * 48
    yield "mixed", ("ink", mixed, ((0, 48), (49, 425), (51, 559), (560, 608)))

    # A long uniform section sits between two largely distinct sections.
    quiet = ("\tready",) * 16
    first = quiet + tuple(f"A\t{i}" for i in range(80))
    last = tuple(f"B\t{i}" for i in range(80)) + quiet
    gap = ("",) * 4
    uneven = first + gap + quiet * 32 + gap + last
    yield "uneven", ("tabs", uneven, ((0, 96), (100, 612), (616, 712)))

    # The opposite distribution has a quiet body on either side of a detail list.
    book = first[-8:] + quiet * 32 + gap + rows + gap + quiet * 32 + last[:8]
    yield "quiet bodies", ("tabs", book, ((0, 520), (524, 652), (656, 1176)))

    # A much larger second section escapes the edge and middle samples.
    skew = rows[:32] + gap + quiet * 32 + gap + rows[32:96] + gap + rows[96:]
    yield "skew", ("tabs", skew, ((0, 32), (36, 548), (552, 616), (620, 652)))

    # Many isolated spans followed by a bridge across earlier components.
    backwards = tuple((i, i + 2) for i in range(252, -1, -4))
    yield "bridge", ("ink", tuple(range(256)), backwards + ((15, 221), (89, 223)))


def edges(trial, rival):
    records = Struct("<IhhhH")
    sources = {
        "ink": (0, -1, 1 << 500, -7, -7, 0),
        "tabs": ("", "\r\n\t", "x\t\t\t", "é\t雪", "x\t\t\t", "a\0b\t"),
        "packets": tuple(records.pack(i, -32768, 32767, -i, 65535)
                         for i in (0, 1, 1, 0, 2, 3)),
    }
    pairs = ((None, None), (-8, 2), (1, 5), (-2, None), (0, 1), (1, 2),
             (2, 2), (8, 3), (-(1 << 90), 1 << 90), (None, -1))
    count = 0
    for kind, rows in sources.items():
        for data, requests in (((), ()), ((), pairs), (rows, ()), (rows[:1], pairs),
                               (rows, ((0, 1),)), (rows, ((0, 0),)),
                               (rows, ((0, 6),) * 8), (rows, ((6, 2),) * 8),
                               (rows, ((0, 1), (1, 3), (3, 4), (5, 6)))):
            verify((kind, requests), (kind, data, requests), trial, rival)
            count += 1
        for requests in itertools.product(pairs, repeat=3):
            verify((kind, requests), (kind, rows, requests), trial, rival)
            count += 1
    # A cached unary packet must still be wrapped in a one-element tuple.
    repeated = sources["packets"][:1] * 30
    verify("unary packet", ("packets", repeated, ((0, 1), (4, 30))), trial, rival)
    return count + 1


def main():
    if len(sys.argv) != 3:
        raise SystemExit("expected trial.py and competitor.py")
    trial = load("original", sys.argv[1])
    rival = load("rival", sys.argv[2])
    print("Rows in order of direct, strong, overlap, rival and new.")
    for seed in (1, 2):
        for label, payload in trial.cases(seed).items():
            measure(f"{seed} {label}", payload, trial, rival)
    for name, payload in examples():
        measure(name, payload, trial, rival)
    print(f"{edges(trial, rival)} more edge cases passed.")


if __name__ == "__main__":
    main()
