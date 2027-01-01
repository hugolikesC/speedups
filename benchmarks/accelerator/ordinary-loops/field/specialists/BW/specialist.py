"""Compare integer probe logs without constructing a list of differences.

Three dot products give the squared error for the complete logs. Locate
gaps with forward list searches and deduct their contributions. A joint
outage is visited twice but contributes zero both times.
"""

import math


def _paired(reference, probe, missing):
    error = 0
    for left, right in zip(reference, probe, strict=True):
        if left != missing and right != missing:
            delta = left - right
            error += delta * delta
    return error


def total(reference, probe, missing):
    # Use a single pass for short logs, older Python and non-list inputs.
    dot = getattr(math, "sumprod", None)
    if (
        dot is None
        or type(reference) is not list
        or type(probe) is not list
        or len(reference) < 64
        or len(reference) != len(probe)
        or type(missing) is not int
    ):
        return _paired(reference, probe, missing)

    # Bound the work spent on individual gaps before taking the single
    # pass instead. Each search resumes after the previous missing slot.
    size = len(reference)
    budget = size // 8
    excluded = 0
    for log, other in ((reference, probe), (probe, reference)):
        find = log.index
        start = 0
        while start < size:
            try:
                i = find(missing, start)
            except ValueError:
                break
            if not budget:
                return _paired(reference, probe, missing)
            budget -= 1
            delta = missing - other[i]
            excluded += delta * delta
            start = i + 1

    squares = dot(reference, reference) + dot(probe, probe)
    return squares - 2 * dot(reference, probe) - excluded
