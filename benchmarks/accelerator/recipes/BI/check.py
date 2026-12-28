"""Small deterministic checks for the museum print queue."""

import example
from speedups.accelerator import Accelerator


def immutable(value):
    if type(value) is tuple:
        for part in value:
            immutable(part)
    else:
        assert value is None or type(value) in (int, str, bytes, bool)


def check_result(result, payload):
    (_, _, labels, k), frames = payload
    assert type(result) is tuple and len(result) == len(frames)
    assert len(repr(result).encode()) < 1024 * 1024
    for jobs in result:
        assert type(jobs) is tuple and len(jobs) <= k
        ids = set()
        for job in jobs:
            assert type(job) is tuple and len(job) == 3
            i, priority, text = job
            assert type(i) is int and 0 <= i < len(labels) and i not in ids
            assert type(priority) is int and 1 <= priority <= 6
            assert type(text) is str and text
            ids.add(i)
        assert jobs == tuple(sorted(jobs, key=lambda job: (-job[1], job[0])))


def compare(payload, engines, hand=None):
    immutable(payload)
    original = repr(payload)
    assert len(original.encode()) < 2 * 1024 * 1024
    want = example.direct(payload)
    check_result(want, payload)
    if hand is not None:
        assert want == hand
    for engine in engines:
        got = example.integrated(engine, payload)
        check_result(got, payload)
        assert got == want
    assert repr(payload) == original


def small(engines):
    galleries = (("Arch", 0), ("Loft", 8))
    exhibits = ((0, "Forms"), (1, "Ink"), (0, None))
    labels = ((0, 2, "Arch / Old"), (1, 3, None), (0, 2, None),
              (0, 2, None), (2, 3, None), (0, 3, "Arch / Forms"),
              (1, 3, "Loft / Ink"))
    frames = (
        ((), (), ()),
        (((1, 7),), ((0, "Tiles"), (2, "Casts")), ((2, "Arch / Tiles"),)),
        (((1, None),), ((2, None), (0, "Glass")), ()),
        ((), ((0, "Bowls"),), ()),
        (((0, None),), (), ()),
        ((), (), ((3, "Arch / Bowls"), (0, "Arch / Bowls"), (5, "Arch / Bowls"))),
        (((0, 0),), (), ()),
        ((), ((0, "Bowls"),), ()),
    )
    expected = (
        ((2, 4, "Arch / Forms"), (3, 4, "Arch / Forms"), (0, 3, "Arch / Forms")),
        ((1, 6, "Loft / Ink"), (4, 6, "Arch / Casts"), (5, 5, "Arch / Tiles")),
        ((5, 5, "Arch / Glass"), (3, 4, "Arch / Glass"), (0, 3, "Arch / Glass")),
        ((5, 5, "Arch / Bowls"), (3, 4, "Arch / Bowls"), (0, 3, "Arch / Bowls")),
        (), (), ((2, 3, "Arch / Bowls"),), ((2, 3, "Arch / Bowls"),),
    )
    compare(((galleries, exhibits, labels, 3), frames), engines, expected)


def main():
    name = example.label()
    assert type(name) is str and 1 <= len(name) <= 70 and name.isascii()
    assert all(ch.isalnum() or ch in " -" for ch in name)
    engines = (Accelerator(), Accelerator(verify=True), Accelerator(strategy="direct"),
               Accelerator(strategy="reuse", capacity=3, verify=True))
    small(engines)
    seen = set()
    for seed in (1, 2):
        cases = example.inputs(seed)
        assert type(cases) is dict and tuple(cases) == ("local", "turnover")
        assert repr(cases) == repr(example.inputs(seed))
        for mode, payload in cases.items():
            assert payload not in seen
            seen.add(payload)
            setup, frames = payload
            assert 8 <= len(frames) <= 32
            records = sum(map(len, setup[:3])) + sum(
                len(batch) for frame in frames for batch in frame)
            assert 500 <= records <= 5000
            compare(payload, engines)
            print(seed, mode, records, "records", len(repr(payload).encode()), "bytes")
    print("Museum label checks passed")


if __name__ == "__main__":
    main()
