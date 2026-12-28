"""Latency headroom queries on a frozen operations log."""

from random import Random


def cases(seed):
    draw = Random(seed).random
    n = 3584 + int(513 * draw())
    log = []
    while len(log) < n:
        run = min(32 + int(129 * draw()), n - len(log))
        margin = int(61 * draw()) - 20
        log.extend(margin + int(9 * draw()) - 4 for _ in range(run))

    # Three consecutive operations suffer the same worst overrun.
    incident = n // 2 + int((n // 4) * draw())
    log[incident:incident + 3] = [-64] * 3

    requests = []
    for batch in range(76):
        if batch == 38:
            requests.append(())
        # Standard trailing counts, then windows since selected operations.
        queries = [(n - k, n) for k in (1, 8, 32, 128, 512, 2048, n)]
        for _ in range(6 + int(7 * draw())):
            queries.append((int(n * draw()), n))

        # Audit a closed portion of the log, sometimes from its beginning.
        end = 2 + int((n - 2) * draw())
        start = 0 if batch % 4 == 0 else 1 + int((end - 1) * draw())
        queries.insert(batch % len(queries), (start, end))
        if batch % 5 == 0:
            queries.append(queries[-1])
        if batch % 3 == 0:
            cursor = n if batch % 2 == 0 else end
            queries.append((cursor, cursor))
        requests.append(tuple(queries))
    return {"ops-log-windows": (tuple(log), requests)}


def _scan(values, left, right):
    value = min(values[left:right])
    return value, values.index(value, left, right)


class _Log:
    def __init__(self, spec):
        self._values = spec
        n = len(spec)
        suffix = [(None, None)] * (n + 1)
        best = (spec[-1], n - 1)
        suffix[n - 1] = best
        for i in range(n - 2, -1, -1):
            if spec[i] <= best[0]:
                best = (spec[i], i)
            suffix[i] = best
        self._suffix = suffix

        # Near-square-root blocks for historical windows.
        width = 1 << (n.bit_length() // 2)
        self._width = width
        self._blocks = tuple(_scan(spec, i, i + width)
                             for i in range(0, n - width + 1, width))

    def _audit(self, left, right):
        width = self._width
        first = (left + width - 1) // width
        stop = right // width
        if first >= stop:
            return _scan(self._values, left, right)
        best = min(self._blocks[first:stop])
        if left < first * width:
            best = min(best, _scan(self._values, left, first * width))
        if stop * width < right:
            best = min(best, _scan(self._values, stop * width, right))
        return best

    def apply(self, request):
        suffix = self._suffix
        n = len(self._values)
        answers = []
        for left, right in request:
            if right == n:
                answers.append(suffix[left])
            elif left == right:
                answers.append((None, None))
            elif suffix[left][1] < right:
                answers.append(suffix[left])
            else:
                answers.append(self._audit(left, right))
        return tuple(answers)


def special(spec):
    return _Log(spec)
