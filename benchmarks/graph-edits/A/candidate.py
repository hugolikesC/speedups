"""Incremental evaluation by a forward sweep through reachable nodes."""

from operator import itemgetter


def _projection(targets):
    if len(targets) > 1:
        return itemgetter(*targets)
    if targets:
        index = targets[0]
        return lambda values: (values[index],)
    return lambda values: ()


class _Graph:
    __slots__ = ("_values", "_first", "_last", "_marks", "_read", "_result")

    def __init__(self, initial, nodes, targets):
        m = len(initial)
        values = list(initial) + [None] * len(nodes)

        # -1 means unreachable, 0 means reachable with no consumers. Otherwise
        # last[i] is the greatest index of a reachable immediate consumer.
        last = [-1] * len(values)
        first = [None] * m
        for i in targets:
            last[i] = 0

        # Prepend each live operation to one shared chain. Each input can
        # enter the chain directly at its earliest consumer, even far down it.
        step = None
        for i in range(len(values) - 1, m - 1, -1):
            if last[i] < 0:
                continue
            fn, parents = nodes[i - m]
            n = len(parents)
            a = parents[0] if n else None
            b = parents[1] if n > 1 else None
            c = parents[2] if n > 2 else None
            wide = (parents, itemgetter(*parents)) if n > 3 else None
            step = i, last[i], fn, a, b, c, wide, step
            for p in parents:
                if last[p] <= 0:
                    last[p] = i
                if p < m:
                    first[p] = step

        # Compute each reachable value once, including zero-argument constants.
        while step is not None:
            i, _, fn, a, b, c, wide, step = step
            if a is None:
                values[i] = fn()
            elif b is None:
                values[i] = fn(values[a])
            elif c is None:
                values[i] = fn(values[a], values[b])
            elif wide is None:
                values[i] = fn(values[a], values[b], values[c])
            else:
                _, gather = wide
                values[i] = fn(*gather(values))

        self._values = values
        self._first = first
        self._last = last[:m]
        self._marks = [None] * len(values)
        self._read = _projection(targets)
        self._result = self._read(values)

    def apply(self, edits):
        if not edits:
            return self._result

        values = self._values
        marks = self._marks
        mark = object()  # A fresh token makes all earlier marks inactive.
        step = None
        stop = -1
        for p, new in edits.items():
            old = values[p]
            if old is new:
                continue
            values[p] = new
            end = self._last[p]
            if end < 0 or (type(old) is type(new) and old == new):
                continue
            marks[p] = mark
            first = self._first[p]
            if first is not None and (step is None or first[0] < step[0]):
                step = first
            if end > stop:
                stop = end

        if stop < 0:
            return self._result

        # A changed result extends the sweep through its last direct consumer.
        # Every parent has its final value by the time a child is examined.
        while step is not None:
            i, end, fn, a, b, c, wide, step = step
            if i > stop:
                break
            if b is None:
                if a is None or marks[a] is not mark:
                    continue
                new = fn(values[a])
            elif c is None:
                if marks[a] is not mark and marks[b] is not mark:
                    continue
                new = fn(values[a], values[b])
            elif wide is None:
                if (
                    marks[a] is not mark
                    and marks[b] is not mark
                    and marks[c] is not mark
                ):
                    continue
                new = fn(values[a], values[b], values[c])
            else:
                parents, gather = wide
                for p in parents:
                    if marks[p] is mark:
                        break
                else:
                    continue
                new = fn(*gather(values))

            old = values[i]
            if old is new or (type(old) is type(new) and old == new):
                continue
            values[i] = new
            marks[i] = mark
            if end > stop:
                stop = end

        self._result = self._read(values)
        return self._result


def make(initial, nodes, targets):
    """Prepare a fixed graph and its initial target tuple."""
    return _Graph(initial, nodes, targets)
