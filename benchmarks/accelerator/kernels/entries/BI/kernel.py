"""Online map and top-k with scan-resistant admission and lazy read indexes."""

from heapq import nlargest

_PROMOTE = 3


class _Bank(dict):
    """Keep a resident prefix. Only retire unseen entries under pressure."""

    def __init__(self, fn, capacity):
        self._fn = fn
        self._cap = capacity
        self._spill = None
        self._debt = 0
        self._cold = None

    def _compute(self, key, resident):
        return self._fn(key)

    def __missing__(self, key):
        cap = self._cap
        if not cap or len(self) < cap:
            # At zero capacity use this table only until the frame ends.
            value = self[key] = self._compute(key, bool(cap))
            return value
        spill = self._spill
        if spill is None:
            spill = self._spill = {}
        else:
            value = spill.get(key)
            if value is not None:
                return value
        value = spill[key] = self._compute(key, False)
        return value

    def _drop(self, keys):
        for key in keys:
            del self[key]

    def _finish(self, count):
        spill, self._spill = self._spill, None
        cap = self._cap
        if not cap:
            self.clear()
            return
        # The caller has already removed observed keys from the snapshot.
        if self._cold is not None:
            if count:
                self._frames = max(0, self._frames - 1)
                self._left = max(0, self._left - count)
            if not self._cold:
                self._cold = None
            elif spill and not (self._frames or self._left):
                dead, self._cold = self._cold, None
                self._drop(dead)

        if spill and self._cold is None and len(self) == cap:
            self._debt += len(spill)
            if self._debt >= cap:
                self._debt = 0
                self._cold = set(self)
                self._frames = 2
                self._left = 2 * cap


def _reply(values, k):
    if k is None:
        return values
    if k == 1:
        return (values.index(max(values)),)
    positions = range(len(values))
    if k * 16 < len(values):
        return tuple(nlargest(k, positions, key=values.__getitem__))
    return tuple(sorted(positions, key=values.__getitem__, reverse=True)[:k])


class _Stream(_Bank):
    def __init__(self, score, post, initial, k, capacity):
        super().__init__(score, capacity)
        self._post = _Bank(post, capacity)
        self._k = k
        self._last = None
        self._fields = None if initial is None else initial.copy()
        if initial is not None and capacity:
            self._reads = set()
            self._deps = {}
            self._index = {}
            self._scans = 0

    def _read(self, field_name):
        self._reads.add(field_name)
        return self._fields[field_name]

    def _lookup(self, field_name):
        return self._fields[field_name]

    def _link(self, key, names):
        index = self._index
        for name in names:
            if self._scans == _PROMOTE or name in index:
                posting = index.get(name)
                if posting is None:
                    posting = index[name] = set()
                posting.add(key)

    def _compute(self, key, resident):
        if self._fields is None:
            raw = self._fn(key)
        elif not resident:
            raw = self._fn(key, self._lookup)
        else:
            raw = self._fn(key, self._read)
            if self._reads:
                names = self._deps[key] = tuple(self._reads)
                self._reads.clear()
                if self._scans:
                    self._link(key, names)
        post = self._post
        if post._cold is not None:
            post._cold.discard(raw)
        return post[raw]

    def _drop(self, keys):
        if not keys:
            return
        self._last = None
        if self._cold is not None:
            self._cold.difference_update(keys)
        if self._fields is not None:
            for key in keys:
                for name in self._deps.pop(key, ()):
                    posting = self._index.get(name)
                    if posting is not None:
                        posting.remove(key)
                        if not posting:
                            if self._scans == _PROMOTE:
                                del self._index[name]
                            else:
                                self._index[name] = None
        super()._drop(keys)

    def _change(self, changes):
        fields = self._fields
        if not self._cap or not self._deps:
            fields.update(changes)
            return
        dirty = {name for name, value in changes.items() if fields[name] != value}
        if not dirty:
            return
        fields.update(changes)
        index = self._index
        if self._scans == _PROMOTE or all(name in index for name in dirty):
            gone = set()
            for name in dirty:
                posting = index.get(name)
                if posting:
                    gone.update(posting)
            self._drop(gone)
            return

        self._drop({key for key, names in self._deps.items()
                    if not dirty.isdisjoint(names)})
        self._scans += 1
        # Newly changed fields have zero surviving readers. No backfill.
        if self._scans < _PROMOTE:
            for name in dirty:
                index[name] = None
        else:
            index.clear()
            for key, names in self._deps.items():
                self._link(key, names)

    def apply(self, items, changes):
        if changes:
            self._change(changes)
        if self._cold is not None:
            self._cold.difference_update(items)
        last = self._last
        if last is not None and last[0] == items:
            if self._cold is not None:
                self._finish(len(items))
            return last[1]

        before = len(self)
        values = tuple(map(self.__getitem__, items))
        # One post request per newly computed source, including overflow.
        post_count = len(self) - before
        if self._spill is not None:
            post_count += len(self._spill)
        if post_count:
            self._post._finish(post_count)
        result = _reply(values, self._k)
        if self._spill is None and self._cap and len(items) <= self._cap:
            self._last = (items, result)
        self._finish(len(items))
        return result


def make(score, post, initial, k, capacity):
    return _Stream(score, post, initial, k, capacity)
