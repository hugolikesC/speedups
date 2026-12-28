"""Exact online ranking checks using independent full sorts after each batch."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
from pathlib import Path
from random import Random


spec = spec_from_file_location("cover_shortlist", Path(__file__).with_name("workload.py"))
workload = module_from_spec(spec)
spec.loader.exec_module(workload)


def require(condition, reason):
    if not condition:
        raise AssertionError(reason)


def validate(job):
    require(type(job) is tuple and len(job) == 3, "payload")
    initial, k, batches = job
    n, rounds = len(initial), len(batches)
    require(type(initial) is tuple and 256 <= n <= 8192, "initial size")
    require(type(k) is int and 1 <= k <= n, "shortlist length")
    require(type(batches) is tuple and 4 <= rounds <= 64, "batch count")
    require(n * rounds <= 240000 and k * rounds <= 80000, "job budget")
    require(sum(map(len, batches)) <= 60000, "change count")
    require(all(type(x) is int and abs(x) <= 10**12 for x in initial), "initial scores")
    for batch in batches:
        require(type(batch) is tuple, "batch type")
        seen = set()
        for pair in batch:
            require(type(pair) is tuple and len(pair) == 2, "replacement type")
            i, x = pair
            require(type(i) is int and 0 <= i < n and i not in seen, "ID")
            require(type(x) is int and abs(x) <= 10**12, "replacement score")
            seen.add(i)


def advance(instance, scores, k, batch, saved):
    for i, value in batch:
        scores[i] = value
    expected = tuple(sorted(range(len(scores)), key=lambda i: (-scores[i], i))[:k])
    answer = instance.apply(batch)
    require(type(answer) is tuple and all(type(i) is int for i in answer), "answer type")
    require(answer == expected, ("ranking", len(scores), k, batch[:3]))
    saved.append((answer, expected))


def compare(job):
    validate(job)
    initial, k, batches = job
    n = len(initial)
    other_k = min(n, k + 3) if k < n else 1
    first = workload.special(initial, k)
    other = workload.special(initial, other_k)
    a, b = list(initial), list(initial)
    saved = []
    for direct, reverse in zip(batches, reversed(batches)):
        advance(first, a, k, direct, saved)
        advance(other, b, other_k, reverse[::-1], saved)
    require(all(got == expected for got, expected in saved), "saved answers")
    return tuple(got for got, _ in saved[::2])


def edges():
    high = 10**12
    same = (7,) * 256
    # Equal-score IDs outside the stored prefix must still get their turn.
    for k in (1, 2, 12, 127, 255, 256):
        compare((same, k, ((), ((0, -high), (255, high)), ((255, 7), (0, 7)),
                           tuple((i, -high) for i in range(63, -1, -1)), (),
                           tuple((i, 7) for i in range(255, -1, -1)), ())))
    # Nonempty first batch, a change to the cutoff itself and wholesale revisions.
    compare((tuple(range(256)), 8, (((0, high), (255, -high)), ((245, 245), (244, high)),
                                    tuple((i, -i) for i in range(128)),
                                    tuple((i, 0) for i in range(256)), ())))
    compare(((0,) * 8192, 8192, ((), ((8191, high), (2, -high)), (),
                                  ((8191, -high), (2, high)))))
    compare((same, 5, ((),) * 64))
    # Visit all binary score assignments on five contenders with nonadjacent IDs.
    ids = (254, 3, 23, 255, 51)
    compare(((-1,) * 256, 2, tuple(tuple(zip(ids, scores))
                                   for scores in product((0, 1), repeat=5))))


def stress(seed):
    draw = Random(seed).random

    def score():
        return int(draw() * 9) - 4

    for k in (1, 6, 23, 220, 512):
        initial = tuple(score() for _ in range(512))
        batches = []
        for count in (1, 0, 14, 23, 255, 256, 512, 100, 12, 3, 35, 3, 0, 1):
            start = int(draw() * 512)
            step = 1 + 2 * int(draw() * 256)
            batches.append(tuple(((start + step * j) % 512, score()) for j in range(count)))
        compare((initial, k, tuple(batches)))


def main():
    prior = None
    for seed in (1, 2):
        cases = workload.cases(seed)
        require(type(cases) is dict and len(cases) == 1, "case count")
        name, job = next(iter(cases.items()))
        require(type(name) is str and name.isascii() and 1 <= len(name) <= 60
                and all(ch.isalnum() or ch in " -" for ch in name), "name")
        result = compare(job)
        initial, k, batches = job
        require(not batches[0] and len(set(result)) > 1, "opening page and revisions")
        require(len({i for batch in batches for i, _ in batch}) == sum(map(len, batches)),
                "one refresh per image in the generated job")
        require(cases == workload.cases(seed), "repeatability")
        if prior is not None:
            require(prior[0] == name and prior[1] != job and prior[2] != result, "seed variation")
        prior = name, job, result
        print(seed, len(initial), "images,", k, "places,", tuple(map(len, batches)), "writes")
        stress(seed)
    edges()
    print("All rankings, ties, saved answers, input bounds and separate instances passed.")


if __name__ == "__main__":
    main()
