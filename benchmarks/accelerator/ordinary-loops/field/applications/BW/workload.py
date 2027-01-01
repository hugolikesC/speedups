"""Compare two temperature probes that report once per minute.

Both logs keep one slot per minute, including a missing-value code for a
failed reading. Skip a minute if either probe missed it. Sum the squared
differences for the remaining pairs. Readings are tenths of a degree Celsius,
so each unit of the result represents 0.01 square degrees Celsius.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    missing = -32768
    temperature = rng.randint(-100, 250)
    bias = rng.randint(-3, 3)
    reference = []
    probe = []
    for _ in range(n):
        temperature += rng.choice((-1, 0, 0, 0, 1))
        temperature = max(-180, min(350, temperature))
        a = temperature + rng.randint(-2, 2)
        b = temperature + bias + rng.randint(-2, 2)

        # A logger outage loses both readings. Either probe can also fail alone.
        fault = rng.randrange(100)
        reference.append(missing if fault in (0, 1, 2) else a)
        probe.append(missing if fault in (0, 3, 4) else b)
    return reference, probe, missing


def total(reference, probe, missing):
    error = 0
    for a, b in zip(reference, probe, strict=True):
        if a == missing or b == missing:
            continue
        difference = a - b
        error += difference * difference
    return error


def check(reference, probe, missing):
    # Match valid readings by their original minute after removing gaps.
    left = {i: v for i, v in enumerate(reference) if v != missing}
    right = {i: v for i, v in enumerate(probe) if v != missing}
    return sum((left[i] - right[i])**2 for i in left.keys() & right.keys())
