"""Independent full recomputation and contract checks for trial.py."""

from itertools import product

import trial


def require(test, message):
    if not test:
        raise AssertionError(message)


def _legal(value, depth=0):
    if depth > 12:
        return False
    if type(value) is tuple:
        return all(_legal(v, depth + 1) for v in value)
    if type(value) is int:
        return value.bit_length() <= 256
    if type(value) is str:
        return value.isascii()
    return value is None or type(value) in (bytes, bool)


def reference_score(tag, row):
    if tag == "page":
        used = 0
        total = 1
        for word in row:
            if used and used + 1 + word > 24:
                total += 1
                used = 0
            used += word + int(used != 0)
        return total
    if tag == "dispatch":
        idle = work = 0
        for release, duration, deadline in row:
            idle = max(idle, release - work)
            work += duration
            if idle > deadline - work:
                return 0
        return 1
    if tag == "sensor":
        distance = sum(abs(x-y) for x, y in zip(row, row[1:]))
        return int(distance >= 80 * (len(row) - 1))
    raise ValueError(tag)


def verify(payload):
    tag, initial, frames = payload
    current = list(initial)
    expected = []
    for edits, k in frames:
        for index, row in edits:
            current[index] = row
        expected.append(sum(reference_score(tag, r) for r in current) >= k)
    wanted = tuple(expected)
    saved = []
    for method in (trial.direct, trial.strong, trial.optimized):
        answer = method(payload)
        require(type(answer) is tuple and all(type(x) is bool for x in answer),
                "incorrect reply types")
        require(answer == wanted, (tag, method.__name__, answer, wanted))
        saved.append(answer)
        require(method((tag, initial, ())) == (), "empty history")
    require(all(answer == wanted for answer in saved), "old reply changed")
    return wanted


def stress():
    quiet, edge, loud = b"aa", b"\x00P", b"\xff\x00\xff"
    edits = ((), ((1, quiet),), ((0, edge), (0, quiet)), ((0, loud), (2, edge)),
             ((2, quiet), (0, loud), (1, quiet)), ((1, loud),) * 4)
    steps = tuple(product(edits, range(-1, 5)))
    for initial in product((quiet, loud), repeat=3):
        for frames in product(steps, repeat=2):
            verify(("sensor", initial, frames))

    # A changing first witness and a suffix of failing candidates.
    verify(("sensor", (edge,) + (quiet,)*31,
            tuple((((0, row),), 1) for row in (loud, edge, loud, quiet))))
    verify(("sensor", (), (((), 0), ((), 1))))
    verify(("page", ((24,), (12, 11), (12, 12), (24,)*8),
            (((), 12), (((3, (1,)),), 6), (((3, (24,)*8),), 12))))
    early, late = ((2, 3, 5), (8, 1, 9)), ((2, 3, 5), (3, 2, 6))
    verify(("dispatch", (early, late),
            (((), 1), (((1, early),), 2), (((0, late), (1, late)), 1))))
    return 8 * len(steps)**2


def main():
    labels = trial.label()
    require(type(labels) is tuple and len(labels) == len(set(labels)) == 4
            and all(type(s) is str and s.isascii() and 0 < len(s) <= 80 for s in labels),
            "labels")
    first = {}
    for seed in (1, 2):
        jobs = trial.cases(seed)
        require(type(jobs) is dict and tuple(jobs) == ("first", "second", "third", "adverse"),
                "case order")
        require(jobs == trial.cases(seed), "nonrepeatable generator")
        for key, job in jobs.items():
            require(_legal(job) and len(repr(job)) < 2**20, "input contract")
            answer = verify(job)
            if seed == 1:
                first[key] = job
            else:
                require(first[key] != job, "identical inputs across seeds")
            print(seed, key, len(repr(job)), "bytes,", sum(answer), "true of", len(answer))
    print("passed both seeds, boundary cases and", stress(), "two-step histories")


if __name__ == "__main__":
    main()
