"""Range minima for repeated inspection passes over a sampled strip."""

from random import Random


def cases(seed):
    rng = Random(seed)
    n = 4096 + int(512 * rng.random())
    samples = []
    while len(samples) < n:
        level = int(32 * rng.random()) - int(32 * rng.random())
        hold = 2 + int(4 * rng.random())
        samples.extend([level] * hold)

    requests = []
    for step in range(81):
        stop = min(step, 80 - step)
        x = n * stop // 40
        if 0 < stop < 40:
            x += int(25 * rng.random()) - 12

        windows = []
        for _ in range(32 + int(25 * rng.random())):
            before = 80 + int(241 * rng.random())
            after = 80 + int(241 * rng.random())
            windows.append((max(0, x - before), min(n, x + after)))
        windows.extend((
            windows[0],
            (max(0, x - 2), min(n, x + 2)),
            (0, x),
            (x, n),
            (x, x),
        ))
        requests.append(tuple(windows))
        if step == 40:
            requests.append(())  # Idle cycle at the turnaround.

    return {"strip-inspection": (tuple(samples[:n]), requests)}


class _Inspector:
    __slots__ = ("_answers", "_lower", "_next", "_last")

    def __init__(self, spec):
        n = len(spec)
        lower = [0] * n
        following = [n] * n
        stack = []
        for i, value in enumerate(spec):
            # Equal samples stay on the stack so ties go to the left.
            while stack and spec[stack[-1]] > value:
                following[stack.pop()] = i
            if stack:
                lower[i] = stack[-1] + 1
            stack.append(i)

        self._answers = tuple(zip(spec, range(n)))
        self._lower = lower
        self._next = following
        self._last = 0

    def apply(self, request):
        answers, lower, following = self._answers, self._lower, self._next
        i = self._last
        out = []
        for left, right in request:
            if left == right:
                out.append((None, None))
                continue
            # Reuse i if it is still the first minimum through i.
            if not lower[i] <= left <= i < right:
                i = left
            # Each jump strictly decreases the quantized reading.
            while following[i] < right:
                i = following[i]
            out.append(answers[i])
        self._last = i
        return tuple(out)


def special(spec):
    return _Inspector(spec)
