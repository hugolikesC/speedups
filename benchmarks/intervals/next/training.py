"""Nine compact training streams. No transfer inputs or transfer generators."""
from random import Random

FAMILIES = ("sets", "runs", "lookups")
PROFILES = ("short", "reuse", "churn")
SEED = 383729


def scores(rng, i):
    n, k, count = ((2048, 8, 64), (2049, 1, 64), (2305, 24, 64))[i]
    values = tuple(rng.randrange(-100, 100) for _ in range(n))
    requests = []
    for t in range(count):
        size = (2, int(t % 4 == 0), (48 if t % 2 else 512))[i]
        indices = rng.sample(range(n), size) if t else ()
        batch = tuple((x, rng.randrange(-125, 126)) for x in indices)
        if indices and t <= 4:
            batch = ((indices[0], 200 + t), *batch[1:])
        requests.append(batch)
    return (values, k), requests


def events(rng, i):
    s, a, n = ((7, 12, 64), (5, 4, 64), (23, 16, 64))[i]
    nexts = tuple(tuple(rng.randrange(s) for _ in range(a)) for _ in range(s))
    costs = tuple(tuple(rng.randrange(-1000, 1000) for _ in range(a)) for _ in range(s))
    requests = []
    for t in range(n):
        if i == 1:
            runs = tuple((j % 2, (1025, 3000, 511, 4097)[j]) for j in range(4))
        else:
            runs = tuple((rng.randrange(a), rng.randrange(36, 65) if not i else rng.randrange(100, 801))
                         for _ in range(45 if not i else 17))
        if not t:
            runs += ((0, 0),)
        requests.append((t % s, runs))
    return (nexts, costs), requests


def intervals(rng, i):
    n, length, k = ((1024, 64, 40), (4097, 64, 12), (2081, 64, 10))[i]
    spec = (-100, -100) + tuple(rng.randrange(-30, 30) for _ in range(n-2))
    requests = []
    for t in range(length):
        spans = []
        for j in range(k):
            if i == 1:
                lo, hi = ((j*7) % 125, n - (j*29) % 257)
            else:
                span = rng.randrange(40, 56) if i == 0 else rng.randrange(200, n+1)
                lo = rng.randrange(n-span+1)
                hi = lo+span
            spans.append((lo, hi))
        if not t:
            spans[1] = (0, 2)
        if t % 6 == 0:
            spans[-1] = (n, n)
        requests.append(tuple(spans))
    return spec, requests


def reference(family, sample):
    spec, requests = sample
    answer = []
    if family == "sets":
        current = list(spec[0])
        for changes in requests:
            for i, value in changes:
                current[i] = value
            order = sorted(range(len(current)), key=lambda i: (-current[i], i))
            answer.append(tuple(order[:spec[1]]))
    elif family == "runs":
        nexts, costs = spec
        for state, runs in requests:
            total = 0
            for symbol, n in runs:
                for _ in range(n):
                    total += costs[state][symbol]
                    state = nexts[state][symbol]
            answer.append((state, total))
    elif family == "lookups":
        for batch in requests:
            answer.append(tuple(min(((spec[i], i) for i in range(lo, hi)), default=(None, None))
                                for lo, hi in batch))
    else:
        raise ValueError(family)
    return answer


def streams():
    from bulk_trials import Study, stamp, t
    for j, (group, make) in enumerate(zip(FAMILIES, (scores, events, intervals), strict=True)):
        for i, profile in enumerate(PROFILES):
            sample = make(Random(SEED + j*3 + i), i)
            expected = reference(group, sample)
            study = Study(group)
            validator = t.module(study.folder, study.validator + "/validate.py")
            checked = validator.validate(sample)
            t.need(list(map(stamp, expected)) == list(map(stamp, checked)), "training oracle")
            yield group, profile, sample, expected
