"""Compare complete binary masks with the reviewed trial at the supplied path."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
from sys import argv

from workloads import cases, label, special


def reference(line):
    state = 0
    result = bytearray()
    for value in line:
        if value <= 87 or value >= 168:
            state = int(value >= 168)
        result.append(state)
    return bytes(result)


def verify(trial, job):
    tag, lines = job
    assert tag == "light" and type(lines) is tuple
    assert len(repr(job)) < 1024 * 1024
    assert all(type(line) is bytes for line in lines)
    expected = tuple(map(reference, lines))
    for method in (trial.direct, trial.strong, trial.optimized, special):
        result = method(job)
        if (type(result) is not tuple or result != expected
                or any(type(line) is not bytes for line in result)):
            raise AssertionError(method.__name__)
    return result, expected


def main(path):
    spec = spec_from_file_location("reviewed_trial", path)
    trial = module_from_spec(spec)
    spec.loader.exec_module(trial)
    descriptions = label()
    assert type(descriptions) is tuple and len(set(descriptions)) == len(descriptions) == 2
    assert all(type(s) is str and s.isascii() and 0 < len(s) <= 80 for s in descriptions)

    saved = []
    prior = None
    for seed in (1, 2):
        jobs = cases(seed)
        assert type(jobs) is dict and tuple(jobs) == ("ordinary", "adverse")
        assert jobs == cases(seed)
        for key, job in jobs.items():
            assert type(job) is tuple and len(job[1]) == 32
            assert all(len(line) == 384 for line in job[1])
            if prior is not None:
                assert prior[key] != job
            saved.append(verify(trial, job))
        prior = jobs

    hold = bytes([120]) * 97
    edges = (
        (),
        (b"", b"", bytes([255]), b"", bytes([88]), bytes([167]), bytes([168])),
        tuple(bytes([first, x]) for first in (0, 255) for x in range(256)),
        tuple(bytes(seq) for seq in product((87, 88, 167, 168), repeat=4)),
        (bytes([168]) + hold, hold + b"\0", hold + b"\0", bytes([87]) + hold),
        tuple(bytes([220]) + bytes([140]) * k + bytes([0, 0])
              for k in (29, 30, 31, 32, 33, 64, 63, 0)),
        (bytes(80), bytes([170]) + bytes(78) + bytes([200]), bytes(80)),
    )
    for lines in edges:
        saved.append(verify(trial, ("light", lines)))
    assert all(got == want for got, want in saved)
    print("Four generated jobs and seven edge suites passed for all methods.")


if __name__ == "__main__":
    main(argv[1])
