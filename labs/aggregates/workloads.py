"""Generate reproducible point replacements without external data."""
from __future__ import annotations

from random import Random

from operations import AFFINE, MOD, SEGMENT

CASES = ("once", "single", "scattered", "cluster", "balanced", "dense", "mixed",
         "bursts", "overwrites")
REPEATS = {"once": 1, "single": 48, "scattered": 24, "cluster": 16,
           "balanced": 24, "dense": 4, "mixed": 16, "bursts": 96, "overwrites": 4}


def fixture(op, case, n, *, smoke=False):
    rng = Random(36191 + CASES.index(case))

    def record():
        if op is AFFINE:
            return rng.randrange(1, MOD), rng.randrange(MOD)
        if op is SEGMENT and case == "balanced":
            return rng.randrange(100, 201)
        return rng.randrange(-10000, 10001)

    initial = [record() for _ in range(n)]
    if case == "balanced" and op is SEGMENT:
        for i in range(0, n-1, 6):
            initial[i] = initial[i+1] = -500
    current = initial.copy()
    batches = []
    count = min(3, REPEATS[case]) if smoke else REPEATS[case]
    for t in range(count):
        shape = case
        if case == "mixed":
            shape = ("dense", "single", "scattered", "cluster", "repeat",
                     "single", "scattered", "single")[t % 8]
        if shape in ("once", "single"):
            batch = [(rng.randrange(n), record())]
        elif shape == "scattered":
            positions = rng.sample(range(n), max(1, n//64))
            batch = [(i, record()) for i in positions]
        elif shape == "cluster":
            width = max(1, n//32)
            start = rng.randrange(n - width + 1)
            batch = [(i, record()) for i in range(start, start+width)]
        elif shape == "bursts":
            width = min(128, n//2)
            start = rng.randrange(n - width + 1)
            batch = [(i, record()) for i in range(start, start+width)]
        elif shape == "balanced":
            batch = []
            candidates = ([j for j in range(n//2) if j % 3] if op is SEGMENT
                          else range(n//2))
            for pair in rng.sample(candidates, min(16, len(candidates))):
                i = 2*pair
                if op is AFFINE:
                    a, b = current[i]
                    c, d = current[i+1]
                    left, right = (a, (b+1) % MOD), (c, (d-c) % MOD)
                else:
                    left, right = current[i]+1, current[i+1]-1
                batch.extend(((i, left), (i+1, right)))
        elif shape == "dense":
            positions = list(range(n))
            rng.shuffle(positions)
            batch = [(i, record()) for i in positions]
        elif shape == "overwrites":
            # Enough writes to suggest a dense refresh, but just eight
            # distinct positions, all eventually restored.
            positions = rng.sample(range(n), 8)
            batch = [(positions[i % 8], record()) for i in range(n//2)]
            batch.extend((i, current[i]) for i in positions)
        elif shape == "repeat":
            batch = []
            for i in rng.sample(range(n), min(16, n)):
                batch.extend(((i, record()), (i, record()), (i, current[i])))
        else:
            raise ValueError(shape)
        for i, x in batch:
            current[i] = x
        batches.append(batch)
    return initial, batches


def oracle(op, data):
    # Independently evaluate the map on two seeds, or maintain the best
    # subarray ending at the current record. No shared combine or scan code.
    if op is AFFINE:
        zero, one = 0, 1
        for a, b in data:
            zero, one = (a*zero+b) % MOD, (a*one+b) % MOD
        return (one-zero) % MOD, zero
    if op is SEGMENT:
        total = prefix = suffix = best = 0
        for x in data:
            total += x
            prefix = max(prefix, total)
            suffix = max(0, suffix+x)
            best = max(best, suffix)
        return total, prefix, suffix, best
    total = 0
    for x in data:
        total += x
    return total


def verified_answers(op, data, batches):
    # Replay every write in source order and recompute after each batch.
    data = data.copy()
    answers = [oracle(op, data)]
    for batch in batches:
        for i, x in batch:
            data[i] = x
        answers.append(oracle(op, data))
    return answers
