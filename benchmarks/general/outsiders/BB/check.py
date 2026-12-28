"""Pass the path to the trial module as the first argument."""

from importlib.util import module_from_spec, spec_from_file_location
import sys

from workloads import cases, label, special


def exact(a, b):
    assert type(a) is type(b)
    if type(a) is tuple:
        assert len(a) == len(b)
        for x, y in zip(a, b):
            exact(x, y)
    else:
        assert a == b


def verify(module, job):
    name, records, requests = job
    expected = module.direct(job)
    if name == "pack":
        # Independent coordinate calculation and result ordering.
        coordinates = tuple(tuple((slot // cols[g], slot % cols[g])
                                  for g, slot in records[:n]) for cols, n in requests)
        exact(expected, coordinates)
    for method in (module.strong, module.optimized, special):
        exact(method(job), expected)
    return special(job), expected


def validate(job):
    assert type(job) is tuple and len(job) == 3 and job[0] == "pack"
    _, records, requests = job
    assert type(records) is type(requests) is tuple
    assert len(repr(job)) < 2**20 and len(set(records)) == len(records)
    assert all(type(r) is tuple and len(r) == 2 for r in records)
    assert all(type(g) is type(s) is int and g >= 0 and s > 0 for g, s in records)
    for request in requests:
        assert type(request) is tuple
        columns, n = request
        assert type(n) is int and 0 <= n <= len(records)
        assert type(columns) is tuple and all(type(c) is int and c > 0 for c in columns)
        assert all(g < len(columns) for g, _ in records)


def main(path):
    spec = spec_from_file_location("target", path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    names = label()
    assert type(names) is tuple and len(names) == 2 and names[0] != names[1]
    assert all(type(t) is str and t.isascii() and 0 < len(t) <= 80 for t in names)
    saved = []
    for seed in (1, 2):
        jobs = cases(seed)
        assert list(jobs) == ["ordinary", "adverse"] and cases(seed) == jobs
        for key, job in jobs.items():
            validate(job)
            saved.append(verify(module, job))
            assert len(repr(saved[-1][0])) < 2**20
            print(seed, key, len(job[1]), len(job[2]), sum(n for _, n in job[2]))
    assert all(cases(1)[k] != cases(2)[k] for k in cases(1))

    # Two albums can share a coordinate prefix and later diverge in width.
    rows = tuple((g, i) for g, first, end in ((2, 1, 14), (0, 1, 10), (2, 40, 52))
                 for i in range(first, end))
    changes = ((5, 4, 5), (3, 1, 7), (5, 4, 7), (5, 4, 5), (1, 1, 1))
    requests = tuple((c, n) for c in changes
                     for n in (0, 17, 13, 1, len(rows), 22, 12, 23, len(rows)))
    for data in (rows, rows[::-1]):
        saved.append(verify(module, ("pack", data, requests)))
    for job in (
        ("pack", (), ()),
        ("pack", (), (((), 0),)),
        ("pack", ((0, 5),), ()),
        ("pack", ((0, 9), (0, 9), (1, 202)), (((3, 5), 3), ((3, 5), 1))),
        ("count", ((1, b""), (0, bytes((0, 255, 0)))), (((255, 0), 2), ((0, 0), 2))),
        ("title", ((0, "wide title"), (0, "abc")), (((3,), 2), ((12,), 2))),
    ):
        saved.append(verify(module, job))
    for old, expected in saved:
        exact(old, expected)
    print("OK")


if __name__ == "__main__":
    main(sys.argv[1])
