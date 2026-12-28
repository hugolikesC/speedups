"""Bounded memoization for streams of deterministic integer calculations."""

from heapq import nlargest
from itertools import filterfalse, islice


class _Memo:
    """A fixed resident set plus a temporary index for the current frame."""

    __slots__ = ("limit", "data", "debt", "hot")

    def __init__(self, limit):
        self.limit = limit
        self.data = {}
        self.debt = 0
        self.hot = False

    def resolve(self, keys, compute):
        # Return the full vector, number of new evaluations, and whether
        # every requested key is resident. Keys are nonempty.
        data = self.data
        lookup = data.__getitem__
        if self.hot:
            try:
                return tuple(map(lookup, keys)), 0, True
            except KeyError:
                pass

        distinct = dict.fromkeys(keys)
        if data:
            missing = tuple(filterfalse(data.__contains__, distinct))
        else:
            missing = keys if len(distinct) == len(keys) else tuple(distinct)
        count = len(missing)
        if not count:
            self.debt = 0
            self.hot = True
            return tuple(map(lookup, keys)), 0, True

        admit = min(count, self.limit - len(data))
        fresh = compute(missing, admit)
        if admit:
            data.update(islice(zip(missing, fresh), admit))
        fits = admit == count
        if count == len(keys):
            result = fresh
        elif fits:
            result = tuple(map(lookup, keys))
        elif not admit and 8 * count <= len(distinct):
            # A small overshoot need not copy a large hit table. Absent
            # keys append at the end, so exactly these keys pop off again.
            data.update(zip(missing, fresh))
            result = tuple(map(lookup, keys))
            for _ in missing:
                data.popitem()
        else:
            # Keep the persistent dictionary small, even after a huge frame.
            local = dict(zip(missing, fresh))
            if count < len(distinct):
                if len(data) <= 2 * len(distinct):
                    local.update(data)
                else:
                    local.update((x, data[x]) for x in distinct if x in data)
            result = tuple(map(local.__getitem__, keys))

        self.hot = fits
        if fits or admit or not self.limit:
            self.debt = 0
        else:
            # Count distinct hits only. Within-frame repetition never earns
            # residency for an idle set. Rebase after sustained poor reuse.
            hits = len(distinct) - count
            self.debt = max(0, self.debt + count - 4 * hits)
            if self.debt > max(8, 2 * self.limit):
                data.clear()
                self.debt = 0
        return result, count, fits


class _Stream:
    def __init__(self, score, post, initial, k, capacity):
        self._score = score
        self._post = post
        self._fields = None if initial is None else initial.copy()
        self._k = k
        self._source = _Memo(capacity)
        self._middle = _Memo(capacity)
        self._dependencies = {}
        self._previous = self._reply = None
        self._weak = self._pause = 0
        self._first_spill = capacity != 0

    def _update(self, changes):
        fields = self._fields
        changed = {key for key, value in changes.items() if value != fields[key]}
        if not changed:
            return
        fields.update(changes)
        groups = self._dependencies
        resident = self._source.data
        for signature in tuple(groups):
            if not signature.isdisjoint(changed):
                for item in groups.pop(signature):
                    del resident[item]
                self._previous = self._reply = None

    def _finish(self, scores, admit):
        return tuple(map(self._post, scores))

    def _project(self, scores, admit):
        memo = self._middle
        spill = self._first_spill and admit < len(scores)
        # Look for repeated raw values only among actual source misses.
        # During a pause check just a short prefix for renewed reuse.
        if self._pause and not spill:
            sample = scores[:8]
            if (memo.data.keys().isdisjoint(sample)
                    and len(set(sample)) == len(sample)):
                self._pause = max(0, self._pause - len(scores))
                return tuple(map(self._post, scores))
            self._pause = 0

        final, calls, _ = memo.resolve(scores, self._finish)
        if spill:
            # Final answers for the admitted prefix live in the source table.
            # Use the old projections once, then seed the second table from
            # the uncached suffix instead of covering the same keys twice.
            memo = self._middle = _Memo(memo.limit)
            stop = min(len(scores), admit + memo.limit)
            memo.data.update(islice(zip(scores, final), admit, stop))
            self._first_spill = False
            self._weak = self._pause = 0

        if memo.limit:
            if 8 * (len(scores) - calls) >= len(scores):
                self._weak = 0
            else:
                self._weak += len(scores)
                if self._weak >= 64 and (self._first_spill or len(memo.data) == memo.limit):
                    self._pause = 8 * self._weak
                    self._weak = 0
        return final

    def _calculate(self, keys, admit):
        score, fields = self._score, self._fields
        if fields is None:
            return self._project(tuple(map(score, keys)), admit)

        # Only resident source results require persistent dependency records.
        raw = []
        if admit:
            used = set()

            def read(name):
                used.add(name)
                return fields[name]

            for item in islice(keys, admit):
                raw.append(score(item, read))
                if used:
                    self._dependencies.setdefault(frozenset(used), []).append(item)
                    used.clear()
        if admit < len(keys):
            read_now = fields.__getitem__
            raw.extend(score(x, read_now) for x in islice(keys, admit, None))
        return self._project(tuple(raw), admit)

    def apply(self, items, changes):
        if changes:
            self._update(changes)
        if not items:
            return ()
        if items == self._previous:
            return self._reply

        values, _, covered = self._source.resolve(items, self._calculate)
        if not self._source.data:
            self._dependencies.clear()

        k = self._k
        if k is None:
            reply = values
        elif k == 1:
            reply = (values.index(max(values)),)
        elif 16 * k <= len(values):
            reply = tuple(nlargest(k, range(len(values)), key=values.__getitem__))
        else:
            order = sorted(range(len(values)), key=values.__getitem__, reverse=True)
            reply = tuple(order[:k])

        if covered and len(items) <= self._source.limit:
            self._previous, self._reply = items, reply
        else:
            self._previous = self._reply = None
        return reply


def make(score, post, initial, k, capacity):
    return _Stream(score, post, initial, k, capacity)
