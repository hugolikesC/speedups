"""Pass the path of the range-history trial as the first argument."""

from importlib.util import module_from_spec, spec_from_file_location
import sys

from workloads import cases, label, special


def reference(payload):
    # Replay in chronological order with physical lists of resident templates.
    _, rows, reads = payload
    printers = {}
    answers = [None] * len(reads)
    p = 0
    for i in sorted(range(len(reads)), key=lambda i: reads[i][0]):
        cut, key = reads[i]
        while p < cut:
            slot, load, arg = rows[p]
            if load:
                printers[slot] = list(arg)
            else:
                cache = printers.setdefault(slot, [])
                if arg in cache:
                    cache.remove(arg)
                cache.insert(0, arg)
                if len(cache) > 6:
                    cache.pop()
            p += 1
        answers[i] = tuple(printers.get(key, ()))
    return tuple(answers)


def validate(job):
    assert type(job) is tuple and job[0] == "menu" and len(job) == 3
    _, rows, reads = job
    assert type(rows) is type(reads) is tuple and len(repr(job)) < 1 << 20
    for row in rows:
        assert type(row) is tuple and len(row) == 3
        slot, load, arg = row
        assert type(slot) is int and type(load) is bool
        if load:
            assert type(arg) is tuple and len(set(arg)) == len(arg) <= 6
            assert all(type(t) is int for t in arg)
        else:
            assert type(arg) is int
    for r in reads:
        assert type(r) is tuple and len(r) == 2
        assert type(r[0]) is type(r[1]) is int and 0 <= r[0] <= len(rows)


def same(actual, expected):
    assert type(actual) is tuple and len(actual) == len(expected)
    for i, (a, e) in enumerate(zip(actual, expected)):
        assert type(a) is tuple and all(type(t) is int for t in a)
        assert a == e, (i, a, e)


def compare(trial, job):
    validate(job)
    expected = reference(job)
    saved = []
    for method in (special, trial.direct, trial.strong, trial.optimized):
        answer = method(job)
        same(answer, expected)
        saved.append((answer, expected))
    return saved


def edges():
    yield "menu", (), ()
    yield "menu", (), ((0, 4), (0, 7), (0, 4))
    rows = ((2, True, (9, 8, 7, 6, 5, 4)), (2, False, 4), (2, False, 4),
            (5, False, 3), (2, False, 1), (2, True, ()), (2, False, 8))
    yield "menu", rows, ((5, 2), (6, 2), (2, 2), (7, 2), (0, 2),
                         (4, 5), (3, 2), (5, 2), (7, 12))
    many = tuple((0, False, j % 9) for j in range(145))
    yield "menu", many, ((145, 0), (64, 0), (65, 0), (0, 0), (145, 0))
    # No six distinct selections. Multiple full scans exercise index creation.
    repeated = tuple((j % 2, False, j % 4) for j in range(211))
    yield "menu", repeated, ((211, 0), (211, 1), (0, 0), (73, 1), (211, 2), (2, 0))


def main(path):
    spec = spec_from_file_location("history_trial", path)
    trial = module_from_spec(spec)
    spec.loader.exec_module(trial)
    descriptions = label()
    assert type(descriptions) is tuple and len(set(descriptions)) == len(descriptions) == 2
    assert all(type(x) is str and x.isascii() and 0 < len(x) <= 80 for x in descriptions)
    saved = []
    previous = None
    for seed in (1, 2):
        jobs = cases(seed)
        assert type(jobs) is dict and tuple(jobs) == ("ordinary", "adverse")
        for name, job in jobs.items():
            assert previous is None or job != previous[name]
            saved.extend(compare(trial, job))
            print(seed, name, len(job[1]), "records", len(job[2]), "reads")
        assert cases(seed) == jobs
        previous = jobs
    for job in edges():
        saved.extend(compare(trial, job))
    for actual, expected in saved:
        same(actual, expected)
    print("All ordered results and saved replies matched.")


if __name__ == "__main__":
    main(sys.argv[1])
