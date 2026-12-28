"""Online composition with shared read sets and final-value change detection."""

from heapq import nlargest
from itertools import islice


def _rank(values, k):
    if k == 1:
        return (values.index(max(values)),)
    if k * k <= len(values):
        return tuple(nlargest(k, range(len(values)), key=values.__getitem__))
    # Stable sorting preserves the position order of equal values.
    positions = sorted(range(len(values)), key=values.__getitem__, reverse=True)
    if k < len(values):
        del positions[k:]
    return tuple(positions)


class _Fresh:
    """No cross-frame cache. Distinct keys and intermediate values within one call."""

    __slots__ = ("_score", "_post", "_fields", "_k")

    def __init__(self, score, post, initial, k):
        self._score = score
        self._post = post
        self._fields = None if initial is None else initial.copy()
        self._k = k

    def apply(self, items, changes):
        fields = self._fields
        if fields is not None:
            fields.update(changes)
            read = fields.__getitem__
        score, post = self._score, self._post
        sources = dict.fromkeys(items)
        outputs = {}
        for x in sources:
            raw = score(x) if fields is None else score(x, read)
            final = outputs.get(raw)
            if final is None:
                final = outputs[raw] = post(raw)
            sources[x] = final
        values = tuple(map(sources.__getitem__, items))
        return values if self._k is None else _rank(values, self._k)


class _Stream(dict):
    """The dictionary itself maps a source key straight to its final integer."""

    __slots__ = ("_score", "_post", "_fields", "_k", "_cap", "_outputs",
                 "_groups", "_mask", "_live", "_items", "_values", "_reply",
                 "_cut", "_only")

    def __init__(self, score, post, initial, k, capacity):
        self._score = score
        self._post = post
        self._k = k
        self._cap = capacity
        self._fields = None if initial is None else {
            name: [value, i] for i, (name, value) in enumerate(initial.items())}
        self._outputs = {}
        self._groups = {}
        self._mask = self._live = 0
        self._items = self._values = self._reply = self._cut = None
        self._only = True

    def _read(self, name):
        value, bit = self._fields[name]
        self._mask |= 1 << bit
        return value

    def __missing__(self, key):
        if self._fields is None:
            raw = self._score(key)
        else:
            self._mask = 0
            raw = self._score(key, self._read)
            mask = self._mask
            if mask:
                group = self._groups.get(mask)
                if group is None:
                    self._groups[mask] = [key]
                    self._live |= mask
                else:
                    group.append(key)
        final = self._outputs.get(raw)
        if final is None:
            final = self._outputs[raw] = self._post(raw)
        self[key] = final
        return final

    def _trim(self, keys):
        # Keep exact membership when a sparse repair must touch only live keys.
        keep = {x: self[x] for x in keys}
        self.clear()
        self.update(keep)
        if self._groups:
            groups = {}
            self._live = 0
            for mask, members in self._groups.items():
                retained = [x for x in members if x in keep]
                if retained:
                    groups[mask] = retained
                    self._live |= mask
            self._groups = groups
        self._only = True

    def _change(self, changes, same):
        dirty = 0
        for name, value in changes.items():
            entry = self._fields[name]
            if value != entry[0]:
                entry[0] = value
                dirty |= 1 << entry[1]
        if not dirty & self._live:
            return False
        if same and not self._only:
            self._trim(self._items)
        groups = self._groups
        affected = [m for m in groups if m & dirty]
        # All groups mentioning any changed bit will detach. Other bits
        # may overstate the union until their next change, which is safe.
        self._live &= ~dirty
        if not affected:
            return False
        # Detach all old groups before any conditional reads can migrate.
        removed = [groups.pop(m) for m in affected]
        if not same:
            if sum(map(len, removed)) == len(self):
                self.clear()
            else:
                for members in removed:
                    for key in members:
                        del self[key]
            return False

        rebuild = reorder = False
        cut = self._cut
        for members in removed:
            for key in members:
                before = self[key]
                after = self.__missing__(key)  # renew the trace even on equality
                if before == after or rebuild:
                    continue
                if cut is not None:
                    if before < cut and after < cut:
                        continue
                    if before > cut and after > cut:
                        reorder = True
                        continue
                rebuild = True
        if reorder and not rebuild:
            # Membership and the cutoff tie class are unchanged. Restore
            # position order before sorting the winners, in case of new ties.
            items = self._items
            winners = sorted(self._reply)
            winners.sort(key=lambda pos: self[items[pos]], reverse=True)
            self._reply = tuple(winners)
            self._values = None
        return rebuild

    def _rerank(self, items, values):
        old = self._values
        # Matching endpoints only admit a check for local item edits.
        # The proof uses all positions, including the interior and ties.
        if (old is not None and len(old) == len(values)
                and (items[0] == self._items[0] or items[-1] == self._items[-1])):
            cut = self._cut
            reorder = False
            for a, b in zip(old, values):
                if a == b or (a < cut and b < cut):
                    continue
                if a > cut and b > cut:
                    reorder = True
                else:
                    break
            else:
                if not reorder:
                    return self._reply
                winners = sorted(self._reply)
                winners.sort(key=values.__getitem__, reverse=True)
                return tuple(winners)
        return _rank(values, self._k)

    def apply(self, items, changes):
        same = items == self._items
        rebuild = self._change(changes, same) if changes else False
        cap = self._cap
        if same and not rebuild:
            if len(self._outputs) > cap:
                self._outputs = dict(islice(reversed(self._outputs.items()), cap))
            return self._reply

        if not same:
            self._only = not self
        values = tuple(map(self.__getitem__, items))
        if values == self._values:
            # The witness can predate changes strictly below the winner floor.
            reply = self._reply
            values = self._values
        elif self._k is None:
            reply = values
        else:
            reply = _rank(values, self._k) if same else self._rerank(items, values)

        if len(self) > cap:
            self._trim(items[-cap:])
        if len(self._outputs) > cap:
            self._outputs = dict(islice(reversed(self._outputs.items()), cap))
        if len(items) <= cap:
            self._items, self._values, self._reply = items, values, reply
            if self._k is not None:
                self._cut = values[reply[-1]]
        else:
            self._items = self._values = self._reply = self._cut = None
        return reply


def make(score, post, initial, k, capacity):
    if not capacity:
        return _Fresh(score, post, initial, k)
    return _Stream(score, post, initial, k, capacity)
