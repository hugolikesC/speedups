"""Run python3 -B check.py PATH/TO/trial.py for an inspected copy of AA."""

import sys
from importlib.util import module_from_spec, spec_from_file_location
from itertools import product

from workloads import cases, label, special


def load(path):
    spec = spec_from_file_location("reference_trial", path)
    trial = module_from_spec(spec)
    spec.loader.exec_module(trial)
    return trial


def inventory(payload):
    _, limit, requests, history = payload
    answers = []
    for site, initial in requests:
        water = initial
        for bias, peak, field in history:
            whole, part = divmod(peak * field[site], 255)
            water += whole + (part >= 128) + bias
            water = min(limit, max(0, water))
        answers.append(water)
    return tuple(answers)


def compare(target, payload):
    expected = target.direct(payload)
    if payload[0] == "exposure" and expected != inventory(payload):
        raise AssertionError(("forward balance", payload, expected))
    for fn, answer in ((target.direct, expected), (target.strong, target.strong(payload)),
                       (target.optimized, target.optimized(payload)), (special, special(payload))):
        if (type(answer) is not tuple or any(type(x) is not int for x in answer)
                or answer != expected):
            raise AssertionError((fn.__name__, payload, expected, answer))
    return expected, answer


def edges():
    # Empty streams, duplicate sites, different initial levels and both
    # sides of the nearest-litre rounding threshold.
    requests = ((0, 0), (0, 3), (1, 1), (0, 0), (1, 3))
    yield "exposure", 3, (), ()
    yield "exposure", 3, requests, ()
    yield "exposure", 3, requests, ((0, 1, bytes((127, 128))),)
    yield "exposure", 3, requests, ((7, 0, bytes(2)), (-2, 0, bytes(2)))
    yield "exposure", 3, requests, ((-8, 0, bytes(2)), (1, 0, bytes(2)))
    yield "exposure", 3, requests, ((-1, 2, bytes((0, 255))),) * 71
    rows = ((-3, 0, bytes(2)), (-1, 2, bytes((0, 255))),
            (-1, 3, bytes((255, 0))), (2, 1, bytes((127, 128))))
    for history in product(rows, repeat=4):
        yield "exposure", 3, requests, history
    yield "queues", 3, requests, ((2, bytes((0, 1, 0))), (0, b''), (1, b'\x01'))
    yield "wrap", 5, ((1, 0), (3, 5), (9, 2)), ((1, "abc"), (-1, ""), (-1, "abcd"))


def main(path):
    target = load(path)
    descriptions = label()
    assert type(descriptions) is tuple and len(descriptions) == 2
    assert all(type(s) is str and s.isascii() and 0 < len(s) <= 80 for s in descriptions)
    saved = []
    for seed in (1, 2):
        batch = cases(seed)
        assert type(batch) is dict and tuple(batch) == ("ordinary", "adverse")
        for name, payload in batch.items():
            kind, cap, requests, history = payload
            assert type(payload) is tuple and kind == "exposure" and type(cap) is int
            assert type(requests) is tuple and type(history) is tuple
            assert len(repr(payload)) < 2**20
            assert all(type(r) is tuple and all(type(x) is int for x in r)
                       and 0 <= r[0] < 36 and 0 <= r[1] <= cap for r in requests)
            assert all(type(r) is tuple and type(r[0]) is int and type(r[1]) is int
                       and r[1] >= 0 and type(r[2]) is bytes and len(r[2]) == 36
                       for r in history)
            saved.append(compare(target, payload))
            print(seed, name, len(requests), len(history), len(repr(payload)))
        assert batch == cases(seed)
        assert all(batch[k] != cases(3 - seed)[k] for k in batch)
    count = 0
    for payload in edges():
        compare(target, payload)
        count += 1
    if any(first != second for first, second in saved):
        raise AssertionError("saved answers changed")
    print("Four generated jobs and", count, "additional checks passed")


if __name__ == "__main__":
    main(sys.argv[1])
