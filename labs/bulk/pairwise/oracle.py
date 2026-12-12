"""Scalar reference. Iterate aligned records and count categories directly."""
from itertools import product


def tally(left: str, right: str, cohort: str) -> tuple[int, ...]:
    if len(left) != len(right) or len(right) != len(cohort):
        raise ValueError('length mismatch')
    categories = tuple(product('10?', repeat=2))
    result = dict.fromkeys(categories, 0)
    for x, y, member in zip(left, right, cohort):
        if (x, y) not in result or member not in '01':
            raise ValueError('invalid record')
        if member == '1':
            result[x, y] += 1
    return tuple(result.values())
