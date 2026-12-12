"""Two full computations with intra-frame sharing, without tracking reads."""


class Memo(dict):
    """Fresh memo in a reusable mapping. A repeated request shares its answer."""

    def __init__(self, initial, count, compute):
        super().__init__()
        self.values = list(initial)
        self.read = self.values.__getitem__
        self.compute = compute

    def __missing__(self, q):
        value = self.compute(q, self.read, self.__getitem__)
        self[q] = value
        return value

    def apply(self, edits, requests):
        self.clear()
        state = self.values
        for i, x in edits.items():
            state[i] = x
        return tuple(map(self.__getitem__, requests))


_ABSENT = object()


class Slots:
    """Allocate a clean cache for each frame. Look up children by index."""

    def __init__(self, initial, count, compute):
        self.values = list(initial)
        self.read = self.values.__getitem__
        self.count = count
        self.compute = compute

    def ask(self, q):
        answer = self.cache[q]
        if answer is _ABSENT:
            self.cache[q] = answer = self.compute(q, self.read, self.ask)
        return answer

    def apply(self, edits, requests):
        state = self.values
        for i, x in edits.items():
            state[i] = x
        if not requests:
            return ()
        self.cache = [_ABSENT] * self.count
        return tuple(map(self.ask, requests))
