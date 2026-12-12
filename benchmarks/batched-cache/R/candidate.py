"""Strict admission with lookahead over at most K requests per cold window."""


class _Cache(dict):
    """Only this mapping stores results. The separate order maps IDs to None."""

    __slots__ = ("evaluate", "limit", "order")

    def __init__(self, evaluate, limit):
        super().__init__()
        self.evaluate = evaluate
        self.limit = limit
        self.order = {}  # Most recent first at each window boundary.

    def _plan(self, window):
        # The first appearance in reverse order is the last use going forward.
        # Updating an existing key preserves its position. Untouched residents
        # therefore follow the window's IDs in their old relative order.
        planned = dict.fromkeys(reversed(window))
        planned.update(self.order)
        self.order = planned

    def __missing__(self, key):
        if len(self) == self.limit:
            # A window needs at most K distinct IDs. At a full-cache miss the
            # tail is necessarily an old resident unused by this window.
            victim, _ = self.order.popitem()
            del self[victim]
        value = self.evaluate(key)
        self[key] = value
        return value

    def __call__(self, batch):
        if not batch:
            return []
        k = self.limit
        get = self.__getitem__
        if len(batch) <= k or all(map(self.__contains__, batch)):
            # Even a long all-hit batch fits in one plan.
            self._plan(batch)
            return list(map(get, batch))

        answer = []
        for start in range(0, len(batch), k):
            window = batch[start:start + k]
            self._plan(window)
            answer.extend(map(get, window))
        return answer


def run(evaluate, batches, max_entries):
    """Yield a fresh answer list per batch, with no state shared across runs."""
    return map(_Cache(evaluate, max_entries), batches)
