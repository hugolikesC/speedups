"""Choose minimum-charge disjoint one-step interventions in a single frame."""

from fractions import Fraction
from typing import NamedTuple

from window import Trace, simulate


class PairPlan(NamedTuple):
    starts: tuple[int, ...]           # first position of each two-request intervention
    saved: int | Fraction             # exact savings relative to ordinary LRU
    baseline: Trace
    trace: Trace


def _charge(mapping, item, default):
    if mapping is None:
        return default
    value = mapping[item]
    if type(value) not in (int, Fraction) or value < 0:
        raise ValueError("use nonnegative integer or Fraction charges")
    return value


def optimize(capacity, requests, costs=None, *, initial=(), retire=None):
    """Return an optimal mix of LRU and oldest-two, one-step decisions.

    The entire frame and its charges must be known for planning. costs and
    retire map IDs to nonnegative integers or Fractions, defaulting to unit
    evaluation cost and free eviction. No future frame is needed.
    """
    ids = tuple(requests)
    base = simulate(capacity, ids, initial=initial, choose=(1, 0))
    if capacity < 2 or not base.evictions:
        return PairPlan((), 0, base, base)

    victims = dict(base.evictions)
    n = len(ids)
    # best[j] is the maximum saving on the first j requests. Skip the
    # later intervention on a tie. A selected pair ends at position j-1.
    best = [0]*(n+1)
    take = bytearray(n+1)
    for j in range(2, n+1):
        best[j] = best[j-1]
        x = ids[j-1]
        if victims.get(j-2) == x:
            saving = _charge(costs, x, 1) + _charge(retire, x, 0)
            candidate = best[j-2] + saving
            if candidate > best[j]:
                best[j] = candidate
                take[j] = 1

    starts = []
    j = n
    while j >= 2:
        if take[j]:
            starts.append(j-2)
            j -= 2
        else:
            j -= 1
    starts.reverse()
    # A pair brings the second eviction forward, cancels the first
    # eviction and the second miss, and restores LRU's exact state.
    selected = set(starts)
    skipped = {i+1 for i in starts}
    trace = Trace(
        tuple(i for i in base.misses if i not in skipped),
        tuple((i, victims[i+1] if i in selected else x)
              for i, x in base.evictions if i not in skipped),
        base.end,
    )
    return PairPlan(tuple(starts), best[n], base, trace)
