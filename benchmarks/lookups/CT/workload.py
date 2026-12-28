"""Minimum spare capacity under a repeating half-day reservation plan."""

from random import Random


_PERIOD = 48  # Quarter hours in one shift
_EMPTY = (None, None)


def cases(seed):
    """Generate batches of whole-shift reservations over six to nine weeks."""
    draw = Random(seed).random
    shifts = 2 * (42 + int(22 * draw()))
    plan = tuple(96 - int(113 * draw()) for _ in range(_PERIOD))
    spec = plan * shifts
    n = len(spec)

    requests = [(), ((0, n), (n, n), (n - _PERIOD, n), (0, n))]
    for _ in range(72):
        batch = []
        for _ in range(30 + int(19 * draw())):
            duration = 1 + int(28 * draw())
            start = int((shifts - duration + 1) * draw())
            batch.append((start * _PERIOD, (start + duration) * _PERIOD))
        # A cancelled reservation keeps its place in the batch.
        at = int(len(batch) * draw())
        left = batch[at][0]
        batch.insert(at, (left, left))
        requests.append(tuple(batch))
    return {"batch-schedules": (spec, requests)}


class _Schedule:
    def __init__(self, spec):
        self._spec = spec
        plan = spec[:_PERIOD]
        low = min(plan)
        first = plan.index(low)
        self._winners = tuple(
            (low, i) for i in range(first, len(spec), _PERIOD)
        )

    def apply(self, request):
        winners = self._winners
        result = []
        for left, right in request:
            if left == right:
                result.append(_EMPTY)
                continue
            winner = winners[left // _PERIOD]
            if left <= winner[1] < right:
                result.append(winner)
            else:
                # Even across a shift boundary, one period covers every phase.
                stop = min(right, left + _PERIOD)
                value = min(self._spec[left:stop])
                result.append((value, self._spec.index(value, left, stop)))
        return tuple(result)


def special(spec):
    """Expect one or more complete copies of the same 48-slot plan."""
    return _Schedule(spec)
