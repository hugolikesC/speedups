"""Online interval lookup with rollback to the first unstable decision."""

from bisect import bisect_left, bisect_right, insort
from itertools import accumulate, repeat


_STOP = 1 << 256


def _resume(history, x):
    # A record stores the bounds AFTER a test, but the cursor and output
    # length BEFORE it. The bottom record is valid for every legal setting.
    low, high, cursor, length = history[-1]
    while x < low or x >= high:
        _, _, cursor, length = history.pop()
        low, high, _, _ = history[-1]
    return low, high, cursor, length


def _lines(tokens):
    prefix = tuple(accumulate(tokens, initial=0))
    n = len(tokens)
    history = [(0, _STOP, 0, 0)]
    ends = []

    def evaluate(width):
        low, high, start, cut = _resume(history, width)
        del ends[cut:]
        while start < n:
            base = prefix[start]
            cap = base + width
            end = start + 1
            if end < n and prefix[end + 1] <= cap:
                end = bisect_right(prefix, cap, end + 2) - 1
                need = prefix[end] - base
            else:
                need = 0  # a singleton is legal even if oversized
            over = prefix[end + 1] - base if end < n else _STOP
            if need > low or over < high:
                if need > low:
                    low = need
                if over < high:
                    high = over
                history.append((low, high, start, len(ends)))
            ends.append(end)
            start = end
        return low, high, tuple(ends)

    return evaluate


def _samples(values):
    n = len(values)
    history = [(0, _STOP, 1, 1)]
    kept = [0]

    def evaluate(limit):
        low, high, i, cut = _resume(history, limit)
        del kept[cut:]
        center = values[kept[-1]]
        left, right = center - low, center + low
        for j in range(i, n):
            value = values[j]
            if value < left or value > right:
                distance = abs(value - center)
                if distance > limit:
                    if distance < high:
                        high = distance
                        history.append((low, high, j, len(kept)))
                    kept.append(j)
                    center = value
                else:
                    low = distance
                    history.append((low, high, j, len(kept)))
                left, right = center - low, center + low
        return low, high, tuple(kept)

    return evaluate


def _routes(graph):
    target = len(graph) - 1
    parent = [-1] * len(graph)
    parent[0] = 0
    paid = [0] * len(graph)
    queue = [0]
    history = [(0, _STOP, (0, 0), 1)]

    def evaluate(limit):
        low, high, (head, offset), cut = _resume(history, limit)
        # The discovery queue doubles as the undo log for visited marks.
        while len(queue) > cut:
            parent[queue.pop()] = -1
        while head < len(queue):
            v = queue[head]
            row = graph[v]
            # If this row reaches the goal, a newly enabled edge to
            # anyone else in the same row cannot win in as few hops.
            ceiling = high
            for j in range(offset, len(row)):
                u, fee = row[j]
                if parent[u] != -1:
                    continue
                if fee > limit:
                    if u == target and fee < ceiling:
                        ceiling = fee
                    if fee < high:
                        high = fee
                        history.append((low, high, (head, j), len(queue)))
                    continue
                if fee > low:
                    low = fee
                    history.append((low, high, (head, j), len(queue)))
                if u == target:
                    # Only the selected edges need survive a tightening
                    # for the answer. Resuming the search needs the full log.
                    path = [u, v]
                    floor = fee
                    while v:
                        if paid[v] > floor:
                            floor = paid[v]
                        v = parent[v]
                        path.append(v)
                    path.reverse()
                    return floor, ceiling, tuple(path)
                parent[u] = v
                paid[u] = fee
                queue.append(u)
            head += 1
            offset = 0
        return 0, high, ()

    return evaluate


def _stream(queries, evaluate):
    # Keep a short mutable sorted run. Equal-sized full runs are merged
    # in pairs. Older bands survive reversals and long working sets.
    runs = []
    low, high, answer = 0, 0, None
    smallest, largest = _STOP, 0
    out = []
    for x in queries:
        if x < low or x >= high:
            if smallest <= x < largest:
                probe = (x + 1,)
                for run in reversed(runs):
                    j = bisect_left(run, probe) - 1
                    if j >= 0 and x < run[j][1]:
                        low, high, answer = run[j]
                        break
            if x < low or x >= high:
                band = evaluate(x)
                low, high, answer = band
                if low < smallest:
                    smallest = low
                if high > largest:
                    largest = high
                if not runs or len(runs[-1]) >= 32:
                    runs.append([band])
                else:
                    insort(runs[-1], band)
                    while len(runs) > 1 and len(runs[-1]) == len(runs[-2]):
                        newer = runs.pop()
                        runs[-1].extend(newer)
                        runs[-1].sort()
        out.append(answer)
    return tuple(out)


def improved(payload):
    operation, data, queries = payload
    if operation == "asof":
        if not data or data[0] >= _STOP:
            return tuple(0 for _ in queries)
        if data[-1] <= 0:
            count = len(data)
            return tuple(count for _ in queries)
        if data[0] == data[-1]:
            stamp, count = data[0], len(data)
            return tuple(count if x >= stamp else 0 for x in queries)
        return tuple(map(bisect_right, repeat(data), queries))
    if operation == "wrap":
        evaluate = _lines(data)
    elif operation == "sensor":
        if not data:
            return tuple(() for _ in queries)
        evaluate = _samples(data)
    elif operation == "route":
        if len(data) == 1:
            return tuple((0,) for _ in queries)
        evaluate = _routes(data)
    else:
        raise ValueError(operation)
    return _stream(queries, evaluate)
