"""Run with the path to a reviewed trial.py as the first argument."""

from importlib.util import module_from_spec, spec_from_file_location
import sys

from workloads import cases, label, special


def replay(payload):
    """Inspect one unit start at a time using the two clock boundaries."""
    _, (day, now), lots = payload
    result = []
    for count, step, opening, width in lots:
        close = opening + width
        hits = 0
        for _ in range(count):
            if opening <= now < close or now < close - day:
                hits += 1
            now = (now + step) % day
        result.append((hits, now))
    return tuple(result)


def verify(payload, methods):
    op, clock, lots = payload
    assert type(payload) is tuple and op == "shutter"
    assert len(repr(payload).encode("utf-8")) <= 2**20
    assert type(clock) is tuple and all(type(v) is int for v in clock)
    day, phase = clock
    assert 0 <= phase < day and type(lots) is tuple
    for lot in lots:
        assert type(lot) is tuple and all(type(v) is int for v in lot)
        n, step, start, width = lot
        assert n >= 0 and step > 0 and 0 <= start < day and 0 <= width <= day

    expected = replay(payload)
    for method in methods:
        actual = method(payload)
        if (type(actual) is not tuple or actual != expected or
                any(type(pair) is not tuple or len(pair) != 2 or
                    any(type(x) is not int for x in pair) for pair in actual)):
            raise AssertionError((method.__name__, payload, expected, actual))
    return expected


def main(path):
    spec = spec_from_file_location("reviewed_trial", path)
    trial = module_from_spec(spec)
    spec.loader.exec_module(trial)
    methods = (special, trial.direct, trial.strong, trial.optimized)

    names = label()
    assert type(names) is tuple and len(names) == 2
    assert all(type(x) is str and x.isascii() and 0 < len(x) <= 80 for x in names)
    previous = None
    for seed in (1, 2):
        data = cases(seed)
        assert type(data) is dict and tuple(data) == ("ordinary", "adverse")
        assert data == cases(seed)
        for key, payload in data.items():
            if previous is not None:
                assert payload != previous[key]
            verify(payload, methods)
        previous = data

    # Starts at hours 21 through 6 include 22 but exclude 6.
    assert verify(("shutter", (24, 21), ((10, 1, 22, 8),)), methods) == ((8, 7),)
    verify(("shutter", (24, 0), ()), methods)
    verify(("shutter", (1, 0), ((0, 1, 0, 0), (30, 1, 0, 1))), methods)
    # Vary phase and width across an entire small clock. Change opening,
    # spacing and run length while carrying the clock from each previous lot.
    for phase in range(7):
        for width in range(8):
            lots = ((0, 4, 3, width), (1, 2, 1, width), (2, 7, 0, width),
                    (8, 6, 4, width), (9, 3, 2, width), (31, 10, 6, width))
            verify(("shutter", (7, phase), lots), methods)
    print("PASS four methods, both cases for seeds 1 and 2, and 59 edge schedules")


if __name__ == "__main__":
    main(sys.argv[1])
