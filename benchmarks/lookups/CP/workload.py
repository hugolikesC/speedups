"""One-second machine readings: stopped (0), degraded (1), running (2)."""

from random import Random


def cases(seed):
    rng = Random(seed)

    def draw(limit):
        # Use only the reproducible random() stream for integer choices.
        return int(rng.random() * limit)

    n = 60 * (180 + draw(61))
    trace = []
    while len(trace) < n:
        trace.extend([2] * (30 + draw(121)))
        trace.extend([1] * (3 + draw(22)))
        if draw(4) == 0:
            trace.extend([0] * (2 + draw(29)))
    spec = tuple(trace[:n])

    requests = [(), ((0, 0), (0, 2), (n, n), (0, 2))]
    for batch in range(1, 85):
        windows = []
        for _ in range(16 + draw(33)):
            width = 1 if draw(4) == 0 else 1 + draw(16)
            left = draw(n - width + 1)
            windows.append((left, left + width))
        if batch % 7 == 0:
            trim = n // 40
            windows.insert(draw(len(windows) + 1), (draw(trim), n - draw(trim)))
        requests.append(tuple(windows))
    return {"machine-status": (spec, requests)}


class _Status:
    __slots__ = ("_levels", "_issues")

    def __init__(self, spec):
        self._levels = bytes(spec)
        # A zero here marks either a stop or a degradation.
        self._issues = self._levels.replace(b"\x01", b"\x00")

    def apply(self, request):
        levels = self._levels
        issue = self._issues.find
        stop = levels.find
        results = []
        for left, right in request:
            if left == right:
                results.append((None, None))
            elif right == left + 1:
                results.append((levels[left], left))
            else:
                first = issue(0, left, right)
                if first < 0:
                    results.append((2, left))
                elif levels[first] == 0:
                    results.append((0, first))
                else:
                    # Only a later stop can outrank the first degradation.
                    later = stop(0, first + 1, right)
                    results.append((1, first) if later < 0 else (0, later))
        return tuple(results)


def special(spec):
    """Build an independent range-minimum engine for a trace of codes 0, 1, 2."""
    return _Status(spec)
