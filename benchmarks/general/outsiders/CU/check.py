"""Compare all ordered answers with the supplied trial and audit input shapes."""

from importlib.util import module_from_spec, spec_from_file_location
from sys import argv

from workloads import cases, label, special


def verify(trial, payload):
    tag, rows, frames = payload
    original = repr(payload)
    assert len(original) < 2**20
    expected = trial.direct(payload)
    assert len(repr(expected)) < 2**20
    kind = str if tag == "path" else int
    saved = []
    for method in (trial.direct, trial.strong, trial.optimized, special):
        result = method(payload)
        assert type(result) is tuple and len(result) == len(frames)
        for frame in result:
            assert type(frame) is tuple and len(frame) == len(rows)
            assert all(type(x) is kind for x in frame)
        assert result == expected, (method.__name__, payload, expected, result)
        assert repr(payload) == original
        saved.append(result)
    return expected, saved


def check_job(trial, job):
    assert type(job) is tuple
    tag, rows, frames = job
    assert tag == "openings" and type(rows) is type(frames) is tuple
    n = len(frames[0])
    assert 80 <= n <= 120 and 16 <= len(frames) <= 21
    assert 126 <= len(rows) <= 198
    for row in rows:
        assert type(row) is tuple and len(row) == len(set(row)) == 3
        assert all(type(i) is int and 0 <= i < n for i in row)
    for frame in frames:
        assert type(frame) is tuple and len(frame) == n
        assert all(type(x) is int and 0 <= x < 2**48 for x in frame)
    expected, saved = verify(trial, job)
    # Check sample triangles by explicitly testing both halves of each hour.
    for gauges, result in zip(frames, expected):
        for j in (0, len(rows) // 2, len(rows) - 1):
            mask = sum(1 << t for t in range(47)
                       if all((gauges[g] >> t) & 3 == 3 for g in rows[j]))
            assert result[j] == mask
    return expected, saved


def edges(trial):
    full = (1 << 48) - 1
    last = 3 << 46
    answer, _ = verify(trial, ("openings", ((0, 1, 2),), (
        (full, full, full), (last, full, last), (1 << 47, last, last),
        (3, full, 7), (1 | (1 << 47), full, full))))
    assert answer == (((1 << 47) - 1,), (1 << 46,), (0,), (1,), (0,))

    rows = ((0, 0, 1), (1, 2, 0), (1, 2, 0), (3, 3, 3), (4, 3, 4))
    base = (full,) * 8
    changes = tuple(tuple(7 if (mask >> i) & 1 else full for i in range(8))
                    for mask in range(32))
    verify(trial, ("openings", rows, (base, base, base[:-1] + (0,)) + changes))
    verify(trial, ("openings", rows, ()))
    verify(trial, ("openings", (), ((), ())))
    verify(trial, ("openings", (), ((0, 1, 2, 3), (0, 1, 2, 4))))
    verify(trial, ("price", ((0, 1, 2), (1, 1, 1)),
                   ((3, 5000, 2500), (3, 10000, 10000), (1, 0, 5000))))
    verify(trial, ("path", ((1, 0, 1), (2, 1, 1), (1, 0, 1)),
                   (("zone", "tile", "a"), ("zone", "tile", "b"))))


def main(path):
    spec = spec_from_file_location("reference_trial", path)
    trial = module_from_spec(spec)
    spec.loader.exec_module(trial)
    names = label()
    assert type(names) is tuple and len(names) == 2
    assert all(type(n) is str and n.isascii() and 0 < len(n) <= 80 for n in names)
    saved = []
    for seed in (1, 2):
        jobs = cases(seed)
        assert type(jobs) is dict and tuple(jobs) == ("ordinary", "adverse")
        assert cases(seed) == jobs
        assert jobs["ordinary"][1] == jobs["adverse"][1]
        for job in jobs.values():
            saved.append(check_job(trial, job))
        if seed == 1:
            earlier = jobs
        else:
            assert all(jobs[key] != earlier[key] for key in jobs)
    edges(trial)
    for expected, results in saved:
        assert all(result == expected for result in results)
    print("Both seeds, complete ordered outputs, edge cases and saved replies passed.")


if __name__ == "__main__":
    main(argv[1])
