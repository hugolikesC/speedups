"""Exact, batched top k with two indexed heaps."""

_ID_BITS = 31


def _sift(heap, place, rank, i, item, minimum, rise):
    """Fill slot i with item, moving a single path and fixing its inverse map."""
    value = rank[item]
    # Ranks are unique. Testing (a < b) == minimum selects the better
    # heap parent for either the min-heap or the max-heap.
    if rise:
        while i:
            parent = (i - 1) >> 1
            other = heap[parent]
            if (rank[other] < value) == minimum:
                break
            heap[i] = other
            place[other] = ~i if minimum else i
            i = parent
    else:
        size = len(heap)
        child = 2 * i + 1
        while child < size:
            right = child + 1
            if right < size and (rank[heap[right]] < rank[heap[child]]) == minimum:
                child = right
            other = heap[child]
            if (value < rank[other]) == minimum:
                break
            heap[i] = other
            place[other] = ~i if minimum else i
            i = child
            child = 2 * i + 1
    heap[i] = item
    place[item] = ~i if minimum else i


class _TopK:
    __slots__ = ("rank", "place", "winners", "others", "order", "answer")

    def __init__(self, spec):
        scores, k = spec
        # A one-point score lead beats every possible difference in IDs.
        self.rank = [(score << _ID_BITS) - i for i, score in enumerate(scores)]
        ids = sorted(range(len(scores)), key=self.rank.__getitem__, reverse=True)
        self.order = ids[:k]
        self.answer = tuple(self.order)
        self.winners = self.order[::-1]  # weakest first, already a min-heap
        self.others = ids[k:]            # strongest first, already a max-heap
        place = self.place = [0] * len(ids)
        for i, item in enumerate(self.winners):
            place[item] = ~i
        for i, item in enumerate(self.others):
            place[item] = i

    def apply(self, request):
        if not request:
            return self.answer
        rank, place = self.rank, self.place
        winners, others = self.winners, self.others
        dirty = False
        for item, score in request:
            value = (score << _ID_BITS) - item
            old = rank[item]
            if value == old:
                continue
            rank[item] = value
            i = place[item]
            if i < 0:
                dirty = True
                _sift(winners, place, rank, ~i, item, True, value < old)
            else:
                _sift(others, place, rank, i, item, False, value > old)

        # Wait for all changes before deciding membership. Each incoming ID
        # is a final winner, so it only needs to be added to the order once.
        order = self.order
        while others and rank[others[0]] > rank[winners[0]]:
            out, incoming = winners[0], others[0]
            _sift(winners, place, rank, 0, incoming, True, False)
            _sift(others, place, rank, 0, out, False, False)
            order.append(incoming)
            dirty = True

        if dirty:
            # Start from the previous order to preserve runs of unchanged IDs.
            order.sort(key=rank.__getitem__, reverse=True)
            del order[len(winners):]
            self.answer = tuple(order)
        return self.answer


def make(spec):
    return _TopK(spec)
