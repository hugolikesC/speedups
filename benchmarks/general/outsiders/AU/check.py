"""Supply the reviewed trial.py file as the first argument."""

from importlib.util import module_from_spec, spec_from_file_location
from sys import argv

from workloads import cases, label, special


def _reference(payload):
    _, scale, rates, requests = payload
    out = []
    for phase, n, frame in requests:
        # Absolute progress at neighboring ticks determines each advance.
        advances = []
        previous = 0
        for _ in range(n):
            for rate in rates:
                phase += rate
                current = phase // scale
                advances.append(current - previous)
                previous = current
        out.append((phase % scale, frame + previous, bytes(advances)))
    return tuple(out)


def _compare(target, job):
    expected = _reference(job)
    for method in (target.direct, target.strong, target.optimized, special):
        got = method(job)
        assert type(got) is tuple and got == expected, (method.__name__, job)
        for state in got:
            assert type(state) is tuple and len(state) == 3
            assert tuple(map(type, state)) == (int, int, bytes)
    return got, expected


def main(path):
    spec = spec_from_file_location("reviewed_trial", path)
    target = module_from_spec(spec)
    spec.loader.exec_module(target)
    names = label()
    assert type(names) is tuple and len(names) == 2
    assert all(type(x) is str and x.isascii() and 0 < len(x) <= 80 for x in names)
    saved = []
    for seed in (1, 2):
        jobs = cases(seed)
        assert type(jobs) is dict and tuple(jobs) == ("ordinary", "adverse")
        assert cases(seed) == jobs
        for key, job in jobs.items():
            assert cases(3 - seed)[key] != job
            kind, scale, rates, requests = job
            assert kind == "dither" and type(scale) is int and scale > 0
            assert type(job) is type(rates) is type(requests) is tuple
            assert len(rates) == 1 and type(rates[0]) is int and 0 <= rates[0] <= scale
            for req in requests:
                assert type(req) is tuple and all(type(x) is int for x in req)
                phase, ticks, frame = req
                assert 0 <= phase < scale and ticks >= 0
                assert (frame * scale + phase) % rates[0] == 0
            result = _compare(target, job)
            assert len(repr(job)) < 2**20 and len(repr(result[0])) < 2**20
            saved.append(result)
            print(seed, key, len(requests), sum(q[1] for q in requests))

    saved.append(_compare(target, ("dither", 1, (0,), ())))
    for scale in range(1, 10):
        for rate in range(scale + 1):
            requests = tuple((p, n, p - 5) for n in (0, 1, 7, 8, 32, 33, 2)
                             for p in range(scale))
            saved.append(_compare(target, ("dither", scale, (rate,), requests)))
    for rates in ((0, 5, 3, 10), (6,), (7,)):
        req = ((0, 2, 15), (9, 22, 0), (3, 0, 0), (1, 7, -2), (9, 22, 0))
        saved.append(_compare(target, ("dither", 10, rates, req)))
    # Revisit short windows after a request long enough to build a full period.
    req = ((60059, 7, 0), (0, 1001, 71), (1, 2, 99), (60059, 2003, -3))
    saved.append(_compare(target, ("dither", 60060, (24000,), req)))
    assert all(a == b for a, b in saved)
    print(len(saved), "jobs passed with ordered bytes and exact reply types.")


if __name__ == "__main__":
    main(argv[1])
