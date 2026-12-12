"""Two short-list policies with identical state and dependency bookkeeping."""

from lookahead import PanelMap


class ShortMap(PanelMap):
    """Standard LRU or its one-request lookahead variant."""

    peek = False

    def _frame(self, ids):
        cache = self._cache
        out = []
        for i, q in enumerate(ids):
            if type(q) is not str:
                raise TypeError("expected plain string ID")
            entry = cache.get(q)
            if entry is not None:
                cache.move_to_end(q)
                self.hits += 1
            else:
                if len(cache) == self._limit:
                    victim, old = cache.popitem(last=False)
                    if self.peek and cache and i+1 < len(ids) and ids[i+1] == victim:
                        # Retain this answer and displace the second oldest.
                        # Its imminent hit restores the exact LRU order.
                        cache[victim] = old
                        victim, old = cache.popitem(last=False)
                    self._unlink(victim, old)
                    self.evictions += 1
                    del old
                entry = self._evaluate(q)
                cache[q] = entry
            out.append(entry[0])
        return out


class OneMap(ShortMap):
    peek = True
