"""Compare every output with the reviewed trial supplied on the command line."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
from sys import argv

from workloads import cases, label, special


def _compare(trial, payload):
    tag, pages = payload
    original = repr(payload)
    assert len(original) < 2**20
    expected = trial.direct(payload)
    assert type(expected) is tuple and len(expected) == len(pages)
    assert all(type(page) is bytes for page in expected)
    assert len(repr(expected)) < 2**20
    if tag == "stock":
        for source, answer in zip(pages, expected):
            assert answer == bytes(max(0, need - (ready + starting))
                                   for ready, starting, need in
                                   zip(source[::3], source[1::3], source[2::3]))
    for method in (special, trial.strong, trial.optimized, special):
        actual = method(payload)
        assert type(actual) is tuple and all(type(page) is bytes for page in actual)
        assert actual == expected, (method.__name__, payload)
        assert repr(payload) == original


def _edges():
    values = (0, 1, 2, 127, 128, 254, 255)
    mixed = bytes(x for row in product(values, repeat=3) for x in row)
    zero = bytes(3)
    extremes = bytes((255, 255, 0, 0, 0, 255, 128, 127, 255, 0, 254, 255))
    yield "stock", ()
    yield "stock", (b"", b"", zero, zero * 2, zero, b"")
    yield "stock", (mixed, mixed, mixed[::-1], extremes, extremes[::-1])
    yield "stock", (zero * 12, zero * 6 + extremes + zero * 2,
                    bytes((0, 0, 1)) + zero * 10 + bytes((1, 0, 2)))
    yield "stock", (extremes, bytes((0, 0, 255)) * 2731, extremes)
    yield "rgb", (mixed, b"", extremes, mixed[::-1])
    yield "time", (b"", b"\x00\x00\x3b\x00\x3c\x00\x9f\x05", b"\xff\x00")


def main(path):
    spec = spec_from_file_location("reviewed_trial", path)
    trial = module_from_spec(spec)
    spec.loader.exec_module(trial)
    names = label()
    assert type(names) is tuple and len(names) == 2 and names[0] != names[1]
    assert all(type(s) is str and s.isascii() and 0 < len(s) <= 80 for s in names)
    previous = None
    for seed in (1, 2):
        jobs = cases(seed)
        assert type(jobs) is dict and tuple(jobs) == ("ordinary", "adverse")
        assert jobs == cases(seed)
        for name, payload in jobs.items():
            tag, pages = payload
            assert type(payload) is tuple and type(pages) is tuple and tag == "stock"
            assert all(type(p) is bytes and len(p) == 3 * 96 for p in pages)
            assert len(pages) == (32 if name == "ordinary" else 24)
            if previous is not None:
                assert previous[name] != payload
            _compare(trial, payload)
        previous = jobs
    for job in _edges():
        _compare(trial, job)
    print("All four seeded workloads and seven edge cases passed.")


if __name__ == "__main__":
    main(argv[1])
