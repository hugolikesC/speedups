"""Run python3 -B check.py path/to/trial.py after inspecting the target."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
from random import Random
from sys import argv

from competitor import competitor


def oracle(payload):
    kind, key, data, edits = payload

    def earliest():
        if kind == "marker":
            return data.find(key)
        if kind == "vacancy":
            return next((i for i, x in enumerate(data) if x == key), -1)
        return next((i for i in range(len(data) - 1)
                     if abs(data[i] - data[i + 1]) >= key), -1)

    answers = [earliest()]
    for lo, hi, block in edits:
        assert 0 <= lo <= hi <= len(data)
        data = data[:lo] + block + data[hi:]
        answers.append(earliest())
    return tuple(answers)


def verify(module, payload, saved):
    expected = oracle(payload)
    for solve in (competitor, module.direct, module.strong, module.optimized):
        got = solve(payload)
        assert type(got) is tuple and all(type(x) is int for x in got)
        assert got == expected, (solve.__name__, payload, got, expected)
        saved.append((got, expected))


def exhaustive():
    blocks = [b for n in range(3) for b in product(range(2), repeat=n)]
    for n in range(5):
        for initial in product(range(2), repeat=n):
            edits = []
            for i in range(n + 1):
                for j in range(i, n + 1):
                    for block in blocks:
                        edits.append((i, j, block))
                        edits.append((i, i + len(block), initial[i:j]))
            for kind, key in (("vacancy", 0), ("jump", 1), ("jump", 0)):
                yield kind, key, initial, tuple(edits)
            changes = tuple((i, j, bytes(b)) for i, j, b in edits)
            for key in (b"\x01", b"\x00\x00", b"\x01\x00\x01", b"\x00"*5):
                yield "marker", key, bytes(initial), changes


def random_jobs(seed):
    rng = Random(seed)
    for kind, key in (("marker", b"aa"), ("marker", b"aba"), ("marker", b"\xff"),
                      ("vacancy", -2), ("jump", 5), ("jump", 1 << 120)):
        def make(n):
            if kind == "marker":
                return bytes(rng.choice(b"aabb\x00\xff") for _ in range(n))
            pool = (-2, 0, 3, 5, -(1 << 120), 1 << 120)
            return tuple(rng.choice(pool) for _ in range(n))

        data = make(123)
        n, edits = len(data), []
        for _ in range(120):
            i = rng.randrange(n + 1)
            j = rng.randint(i, min(i + 15, n))
            block = make(rng.randrange(16))
            edits.append((i, j, block))
            n += len(block) - (j - i)
        yield kind, key, data, tuple(edits)


def main(path):
    if not __debug__:
        raise RuntimeError("Assertions must be enabled")
    spec = spec_from_file_location("review_target", path)
    target = module_from_spec(spec)
    spec.loader.exec_module(target)
    saved = []
    for seed in (1, 2):
        jobs = target.cases(seed)
        assert tuple(jobs) == ("first", "second", "third", "adverse")
        for name, job in jobs.items():
            verify(target, job, saved)
            print(seed, name, len(job[3]) + 1, "answers")
        for job in random_jobs(seed):
            verify(target, job, saved)
    for job in exhaustive():
        verify(target, job, saved)

    edits = ((50, 51, (20,)), (10, 11, (20,)), (10, 11, (0,)), (50, 51, (0,)))
    alarms = "jump", 10, (0,)*256 + (20,), edits*12
    assert competitor(alarms) == (255,) + (49, 9, 49, 255)*12
    verify(target, alarms, saved)
    verify(target, ("marker", b"a"*37, b"a"*256,
                    ((0, 0, b"a"), (0, 1, b""), (100, 101, b"b"))*10), saved)
    verify(target, ("vacancy", 0, (0,)*256,
                    ((0, 0, (1,)), (0, 1, ()))*12), saved)
    assert all(got == expected for got, expected in saved)
    print(len(saved)//4, "jobs,", len(saved), "retained outputs verified")


if __name__ == "__main__":
    main(argv[1])
