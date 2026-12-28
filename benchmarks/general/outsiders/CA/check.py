"""Run python3 -B check.py PATH_TO_TRIAL_PY."""

from importlib.util import module_from_spec, spec_from_file_location
from sys import argv

from workloads import cases, label, special


def verify(target, job):
    kind, data, requests = job
    assert kind == "track" and type(data) is tuple and type(requests) is tuple
    assert all(type(p) is tuple and len(p) == 2 and all(type(v) is int for v in p)
               for p in data + requests)
    assert all(0 <= a <= b < len(data) for a, b in requests)
    oracle = tuple(tuple((data[i + 1][0] - data[i][0], data[i + 1][1] - data[i][1])
                         for i in range(a, b)) for a, b in requests)
    for method in (target.direct, target.strong, target.optimized, special):
        got = method(job)
        assert type(got) is tuple and got == oracle, method.__name__
        assert all(type(view) is tuple for view in got)
        assert all(type(p) is tuple and all(type(value) is int for value in p)
                   for view in got for p in view)


def main(path):
    spec = spec_from_file_location("range_trial", path)
    target = module_from_spec(spec)
    spec.loader.exec_module(target)
    names = label()
    assert type(names) is tuple and len(names) == 2
    assert all(type(s) is str and s.isascii() and 0 < len(s) <= 80 for s in names)
    previous = {}
    for seed in (1, 2):
        jobs = cases(seed)
        assert type(jobs) is dict and tuple(jobs) == ("ordinary", "adverse")
        assert jobs == cases(seed)
        assert jobs["ordinary"][1] == jobs["adverse"][1]
        for name, payload in jobs.items():
            assert type(payload) is tuple and payload != previous.get(name)
            assert len(repr(payload)) < 1 << 20
            verify(target, payload)
            spans = payload[2]
            visits = sum(b - a for a, b in spans)
            union = {i for a, b in spans for i in range(a, b)}
            print(seed, name, len(spans), "views", visits, "visits", len(union), "distinct")
        _, data, panels = jobs["adverse"]
        idle = [i for i in range(len(data) - 1) if data[i] == data[i + 1]
                and (i == 0 or data[i] != data[i - 1])]
        assert len(panels) == 2 * len(idle)
        for i, t in enumerate(idle):
            assert panels[2 * i][1] - 1 == panels[2 * i + 1][0] == t
        previous = jobs

    verify(target, ("track", ((8, -2),), ()))
    verify(target, ("track", ((8, -2),), ((0, 0), (0, 0))))
    points = tuple((i * i - 20, 100 - 3 * i) for i in range(17))
    for spans in (((13, 16), (0, 1), (9, 9)),
                  ((7, 11), (6, 12), (0, 0), (16, 16), (7, 11), (12, 13)),
                  tuple((i, i + 1) for i in range(8)) + ((0, 15), (2, 8)),
                  ((0, 8), (2, 6), (6, 11)) * 87):
        verify(target, ("track", points, spans))
    print("PASS")


if __name__ == "__main__":
    main(argv[1])
