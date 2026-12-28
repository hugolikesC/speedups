"""Run python3 -B check.py /path/to/trial.py after reviewing the trial."""

from importlib.util import module_from_spec, spec_from_file_location
import sys

from workloads import cases, label, special


def forward(payload):
    # Apply assignments in time order, including explicit clears.
    _, rows, spans = payload
    results = []
    for start, end in spans:
        covered = state = 0
        for i in range(start, end):
            mask, value = rows[i]
            state = (state & ~mask) | (value & mask)
            covered |= mask
        results.append((covered, state) if start < end else None)
    return tuple(results)


def verify(actual, expected):
    assert type(actual) is tuple and len(actual) == len(expected)
    for item, want in zip(actual, expected):
        if want is None:
            assert item is None
        else:
            assert type(item) is tuple and len(item) == 2
            assert all(type(v) is int for v in item) and item == want


def check_shape(payload):
    assert type(payload) is tuple and len(payload) == 3
    tag, rows, spans = payload
    assert type(tag) is str and tag == "paint"
    assert type(rows) is type(spans) is tuple
    for pair in rows + spans:
        assert type(pair) is tuple and len(pair) == 2
        assert all(type(x) is int for x in pair)
    assert all(0 <= mask < 2**128 and 0 <= bits < 2**128 for mask, bits in rows)
    assert all(0 <= a <= b <= len(rows) for a, b in spans)
    assert len(repr(payload)) < 2**20


def edges():
    high = 1 << 127
    all_bins = 2**128 - 1
    yield "paint", (), ()
    yield "paint", (), ((0, 0), (0, 0))
    yield "paint", ((0, 0),), ((0, 0), (0, 1), (1, 1))
    rows = ((high | 3, high | 1), (high, 0), (1, 0), (3, 2),
            (all_bins, 1), (1, 0), (high, high))
    spans = ((2, 7), (7, 7), (0, 7), (6, 7), (2, 7), (0, 3), (1, 4),
             (0, 3), (0, 4), (1, 3), (0, 7), (0, 0))
    yield "paint", rows, spans
    rows = tuple((1 << j, (j % 2) << j) for j in range(128)) + ((3, 1),)
    yield "paint", rows, ((0, 128), (32, 128), (0, 129), (1, 129), (97, 129),
                          (31, 96), (32, 96), (32, 64), (63, 65), (31, 96))


def check(trial):
    labels = label()
    assert type(labels) is tuple and len(labels) == 2 and labels[0] != labels[1]
    assert all(type(s) is str and s.isascii() and 0 < len(s) <= 80 for s in labels)
    samples = []
    for seed in (1, 2):
        data = cases(seed)
        assert type(data) is dict and tuple(data) == ("ordinary", "adverse")
        assert data == cases(seed)
        samples.append(data)
    assert all(samples[0][name] != samples[1][name] for name in samples[0])
    jobs = [payload for data in samples for payload in data.values()] + list(edges())
    old = []
    for payload in jobs:
        check_shape(payload)
        expected = forward(payload)
        assert len(repr(expected)) < 2**20
        for fn in (special, trial.direct, trial.strong, trial.optimized):
            answer = fn(payload)
            verify(answer, expected)
            old.append((answer, expected))
    for answer, expected in old:
        verify(answer, expected)
    print("passed", len(jobs), "inputs,", sum(len(p[2]) for p in jobs), "intervals")
    for seed, data in enumerate(samples, 1):
        for name, (_, rows, spans) in data.items():
            print(seed, name, len(rows), len(spans), sum(b - a for a, b in spans))


if __name__ == "__main__":
    spec = spec_from_file_location("reviewed_trial", sys.argv[1])
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    check(module)
