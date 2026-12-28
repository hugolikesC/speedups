"""First matches with a sparse queue of starts that may need another look."""
from heapq import heappop, heappush


class _Edits(dict):
    """A private write overlay for jobs where a complete copy is costly."""

    __slots__ = ('initial',)

    def __init__(self, initial):
        self.initial = initial

    def __missing__(self, index):
        return self.initial[index]


def _storage(initial, writes):
    # Bound the reference copy by a constant multiple of the output length.
    if len(initial) <= 8 * len(writes):
        return list(initial)
    return _Edits(initial)


class _Later:
    """Starts below the scan frontier that could win after the current hit."""

    __slots__ = ('heap', 'marked')

    def __init__(self):
        self.heap = []
        self.marked = set()

    def defer(self, edge, previous, hit, i, width):
        # For a short gap, giving back at most one window's worth of
        # progress is cheaper in storage than tracking separate positions.
        if edge - hit <= width:
            self.heap.clear()
            self.marked.clear()
            return hit
        marked, heap = self.marked, self.heap
        if hit < previous < edge and previous not in marked:
            marked.add(previous)
            heappush(heap, previous)
        # Only starts strictly between the witness and frontier need storage.
        if i <= hit:
            return edge
        for j in range(max(hit + 1, i - width + 1), min(edge, i + 1)):
            if j not in marked:
                marked.add(j)
                heappush(heap, j)
        return edge

    def resume(self, failed, edge, stop, test):
        # All starts through failed have just been ruled out.
        while self.heap:
            j = heappop(self.heap)
            self.marked.remove(j)
            if j > failed and test(j):
                return j, edge
        if edge == stop:
            return stop, stop
        for j in range(edge if edge > failed else failed + 1, stop):
            if test(j):
                return j, j
        return stop, stop


def _quotes(rule, initial, writes):
    need, budget = rule
    stop = len(initial)
    hit = stop
    for j, (space, price) in enumerate(initial):
        if space >= need and price <= budget:
            hit = j
            break
    a = _storage(initial, writes)

    def test(j):
        space, price = a[j]
        return space >= need and price <= budget

    later = _Later()
    edge = hit
    answer = hit if hit < stop else -1
    out = [answer]
    for i, value in writes:
        a[i] = value
        if i <= edge:
            if value[0] >= need and value[1] <= budget:
                if i < hit:
                    if hit < edge:
                        edge = later.defer(edge, hit, i, i, 1)
                    hit = answer = i
                elif hit < i < edge:
                    edge = later.defer(edge, hit, hit, i, 1)
            elif i == hit:
                hit, edge = later.resume(hit, edge, stop, test)
                answer = hit if hit < stop else -1
        out.append(answer)
    return tuple(out)


def _rooms(gap, initial, writes):
    stop = len(initial) - 1
    if stop <= 0:
        return (-1,) * (1 + len(writes))
    hit = stop
    for j in range(stop):
        if initial[j][1] + gap > initial[j + 1][0]:
            hit = j
            break
    a = _storage(initial, writes)

    def test(j):
        return a[j][1] + gap > a[j + 1][0]

    later = _Later()
    edge = hit
    reach = edge + 1
    answer = hit if hit < stop else -1
    out = [answer]
    for i, value in writes:
        a[i] = value
        if i > reach:
            out.append(answer)
            continue
        if i <= hit + 1:
            previous = hit
            if i and a[i - 1][1] + gap > value[0]:
                hit = i - 1
            elif i < stop and value[1] + gap > a[i + 1][0]:
                hit = i
            elif i >= hit:
                hit, edge = later.resume(i, edge, stop, test)
                reach = edge + 1
                answer = hit if hit < stop else -1
                out.append(answer)
                continue
            if hit < previous or (hit == previous and i > hit and hit < edge):
                edge = later.defer(edge, previous, hit, i, 2)
            elif hit > edge:
                edge = hit
            answer = hit if hit < stop else -1
        elif i <= edge:
            edge = later.defer(edge, hit, hit, i, 2)
        reach = edge + 1
        out.append(answer)
    return tuple(out)


def _quotas(limit, initial, writes):
    stop = len(initial) - 2
    if stop <= 0:
        return (-1,) * (1 + len(writes))
    hit = stop
    for j in range(stop):
        if initial[j] + initial[j + 1] + initial[j + 2] > limit:
            hit = j
            break
    a = _storage(initial, writes)

    def test(j):
        return a[j] + a[j + 1] + a[j + 2] > limit

    later = _Later()
    edge = hit
    reach = edge + 2
    answer = hit if hit < stop else -1
    out = [answer]
    for i, value in writes:
        if i > reach:
            a[i] = value
            out.append(answer)
            continue
        old = a[i]
        a[i] = value
        if value > old:
            # Only starts before hit can improve the immediate answer.
            previous = hit
            if i < hit + 2:
                rest = limit - value
                if i >= 2 and a[i - 2] + a[i - 1] > rest:
                    hit = i - 2
                elif i and i <= hit and a[i - 1] + a[i + 1] > rest:
                    hit = i - 1
                elif i < hit and a[i + 1] + a[i + 2] > rest:
                    hit = i
            if hit < previous:
                answer = hit
                if previous == edge and edge - hit <= 3:
                    # No queue entries when the winner was at the frontier.
                    edge = hit
                else:
                    edge = later.defer(edge, previous, hit, i, 3)
                reach = edge + 2
            elif hit < edge and hit < i < reach:
                edge = later.defer(edge, hit, hit, i, 3)
                reach = edge + 2
        elif value < old and hit <= i <= hit + 2 and hit < stop:
            # A decrease cannot invalidate any known failure.
            if a[hit] + a[hit + 1] + a[hit + 2] <= limit:
                if hit == edge:
                    hit += 1
                    while hit < stop and a[hit] + a[hit + 1] + a[hit + 2] <= limit:
                        hit += 1
                    edge = hit
                else:
                    hit, edge = later.resume(hit, edge, stop, test)
                reach = edge + 2
                answer = hit if hit < stop else -1
        out.append(answer)
    return tuple(out)


def improved(payload):
    kind, rule, initial, writes = payload
    if kind == 'quote':
        return _quotes(rule, initial, writes)
    if kind == 'room':
        return _rooms(rule, initial, writes)
    if kind == 'quota':
        return _quotas(rule, initial, writes)
    raise ValueError(kind)
