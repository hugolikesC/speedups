"""Pass the rink workload file as the only argument."""

import sys
from importlib.util import module_from_spec, spec_from_file_location
from os.path import abspath, dirname

sys.path.insert(0, dirname(abspath(__file__)))
from fast import solve


def compare(got, want):
    assert type(got) is type(want)
    if type(want) is tuple:
        assert len(got) == len(want)
        for actual, expected in zip(got, want):
            compare(actual, expected)
    else:
        assert type(want) is int and got == want


def main(path):
    spec = spec_from_file_location("rink", path)
    rink = module_from_spec(spec)
    spec.loader.exec_module(rink)

    def check(jobs):
        expected = tuple(rink.direct(*job) for job in jobs)
        compare(solve(jobs), expected)

    # Generation is prefix stable. Check all lengths against the direct run.
    batch = rink.generate(41, 128)
    expected = tuple(rink.direct(*job) for job in batch)
    for size in range(1, 129):
        compare(solve(batch[:size]), expected[:size])
    for count in (1, 2, 3, 4, 8, 16, 32, 64, 127, 128):
        check(rink.generate(301 + count, count))

    # A three-stop cycle with two extra sessions and a negative edge.
    links, fees = (1, 2, 0, 2, 3), (550, -600, 200, -350, 50)
    probes = ((0, 0), (4, 1), (4, 2), (2, 1), (0, 2), (1, 200), (2, 12))
    check(tuple(("walk", "", (links, fees, (probes * 2)[i:i+size]))
                for size in (1, 2, 3, 4, 7) for i in range(len(probes))))

    # Initial queues may still be partially present after one or two ticks.
    for kind, source, data in batch:
        if kind == "step":
            state, plan, _ = data
            check(tuple((kind, source, (state, plan, t)) for t in (0, 1, 2, 3, 4, 5, 120)))
    print("All checks passed.")


if __name__ == "__main__":
    main(*sys.argv[1:])
