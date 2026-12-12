"""Three-condition filter controls. Timing includes optimization and setup."""
from __future__ import annotations

from itertools import permutations
from time import perf_counter_ns


def fixed_order(i, j, k):
    def apply(predicates, rows):
        first, second, third = predicates[i], predicates[j], predicates[k]
        return [x for x in rows if first(x) and second(x) and third(x)]
    return apply


FIXED = {"".join(str(i + 1) for i in order): fixed_order(*order)
         for order in permutations(range(3))}


def pilot(predicates, rows):
    """Test the first 96 records once per condition, then freeze the order."""
    sample = rows[:96]
    if not sample:
        return []
    masks, costs = [], []
    for test in predicates:
        start = perf_counter_ns()
        mask = [test(x) for x in sample]
        elapsed = max(1, perf_counter_ns() - start)
        masks.append(mask)
        failures = len(sample) - sum(mask)
        costs.append(elapsed / failures if failures else float("inf"))
    out = [x for x, a, b, c in zip(sample, *masks) if a and b and c]
    if len(rows) > len(sample):
        i, j, k = sorted(range(3), key=costs.__getitem__)
        a, b, c = predicates[i], predicates[j], predicates[k]
        out.extend([x for x in rows[96:] if a(x) and b(x) and c(x)])
    return out
