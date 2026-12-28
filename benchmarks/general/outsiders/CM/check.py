"""Run python3 -B check.py path/to/trial.py."""

from importlib.util import module_from_spec, spec_from_file_location
from sys import argv

from workloads import cases, label, special


def oracle(payload):
    _, initial, shares = payload
    total = initial
    scheduled = 0
    decisions = bytearray()
    for weight in shares:
        total += weight
        entitled = total // 256
        decisions.append(entitled - scheduled)
        scheduled = entitled
    return total % 256, scheduled, bytes(decisions)


def edges():
    yield 0, b""
    yield 255, bytes((1,))
    yield 250, bytes((5, 1, 0, 255, 1, 3))
    yield 23, bytes(range(256))
    yield 255, bytes(255)
    yield 0, bytes((255,)) * 257
    yield 9, bytes((64, 32, 96)) * 425 + bytes((2, 1))
    yield 11, bytes((17,)) * 1024 + bytes((220, 8, 1)) * 171
    yield 199, bytes(range(256)) * 16 + bytes((57, 0, 255, 1))
    yield 255, bytes((255,)) * 4097


def verify(payload, target):
    expected = oracle(payload)
    retained = []
    for run in (target.direct, target.strong, target.optimized, special):
        result = run(payload)
        assert type(result) is tuple and len(result) == 3
        assert tuple(map(type, result)) == (int, int, bytes)
        assert result == expected
        retained.append(result)
    return retained, expected


def main(path):
    spec = spec_from_file_location("target_trial", path)
    target = module_from_spec(spec)
    spec.loader.exec_module(target)
    names = label()
    assert type(names) is tuple and len(names) == 2 and names[0] != names[1]
    assert all(type(x) is str and x.isascii() and 0 < len(x) <= 80 for x in names)
    saved = [verify(("raster", credit, data), target) for credit, data in edges()]
    previous = {}
    for seed in (1, 2):
        data = cases(seed)
        assert type(data) is dict and tuple(data) == ("ordinary", "adverse")
        assert data == cases(seed)
        for name, payload in data.items():
            assert type(payload) is tuple and len(payload) == 3
            kind, credit, shares = payload
            assert type(kind) is str and kind == "raster"
            assert type(credit) is int and 0 <= credit < 256
            assert type(shares) is bytes and 3200 <= len(shares) <= 4000
            assert len(repr(payload)) < 2**20
            if previous:
                assert previous[name][2] != shares
            saved.append(verify(payload, target))
        previous = data
    assert all(result == expected for held, expected in saved for result in held)
    print("Passed", len(saved), "jobs across all four implementations")


if __name__ == "__main__":
    main(argv[1])
