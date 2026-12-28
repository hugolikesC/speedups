"""Bounded frame credit for online maps and stable position ranking."""

from collections import defaultdict


class _Bank:
    """Resident entries have zero, one or two credits. New entries start cold."""

    def __init__(self, capacity):
        self.capacity = capacity
        self.data = {}
        self.warm = set()  # at least one credit
        self.hot = set()   # two credits

    def forget(self, keys):
        for key in keys:
            del self.data[key]
        self.warm.difference_update(keys)
        self.hot.difference_update(keys)

    def reward(self, hits, repeats=1):
        self.hot.update(hits if repeats >= 2 else self.warm.intersection(hits))
        self.warm.update(hits)

    def reserve(self, wanted, checkpoint=False):
        """Pin all current hits before making room for any misses."""
        data = self.data
        room = self.capacity - len(data)
        if not data:
            return len(wanted), room, ()
        hits = data.keys() & wanted.keys()
        missing = len(wanted) - len(hits)
        if missing <= room:
            self.reward(hits)
            return missing, room, ()

        # A disjoint sweep spends at most one credit per absent key.
        # Prefer the oldest entries that were cold before this frame.
        preserve = checkpoint and len(hits) >= 2 * missing
        retired = []
        single, double = [], []
        for key in data:
            if key in hits:
                continue
            if key in self.warm:
                if preserve:
                    (double if key in self.hot else single).append(key)
            else:
                retired.append(key)
                room += 1
                if room == missing:
                    break
        if room < missing and preserve:
            # A small edit that still fits can displace absent incumbents
            # to retain the whole frame. Spend single-credit slots first.
            need = missing - room
            retired.extend(single[:need])
            if need > len(single):
                retired.extend(double[:need - len(single)])
            self.hot.difference_update(retired)
            room = missing
        for key in retired:
            del data[key]
        self.warm, self.hot = self.hot | hits, self.warm & hits
        return missing, room, retired

    def commit(self, used):
        """Post results are admitted after the last request of the frame."""
        missing, room, _ = self.reserve(used)
        if not missing:
            return
        if missing <= room:
            self.data.update(used)
        elif room:
            for key, value in used.items():
                if key not in self.data:
                    self.data[key] = value
                    room -= 1
                    if not room:
                        break


def _reply(items, data, k):
    values = tuple(map(data.__getitem__, items))
    if k is None:
        return values
    positions = range(len(items))
    if k == 1:
        return (max(positions, key=values.__getitem__),)
    return tuple(sorted(positions, key=values.__getitem__, reverse=True)[:k])


def _splice(previous, items, data, k):
    """Certify a small rerank using surviving winners and a verified edit."""
    old, _, winners, cutoff = previous
    shift = len(items) - len(old)
    n = min(len(items), len(old))
    if n < max(128, 8 * k) or abs(shift) > 16:
        return None
    if old[0] != items[0] and old[-1] != items[-1]:
        return None

    # Exact slice equality proves both outside spans. A conservative
    # window may include a few unchanged elements.
    left, high = 0, n
    while high - left > 8:
        mid = (left + high) // 2
        if old[left:mid] == items[left:mid]:
            left = mid
        else:
            high = mid
    tail = max(0, n - left - 16)
    stop, end = len(old) - tail, len(items) - tail
    if tail and old[stop:] != items[end:]:
        return None

    candidates = [p if p < left else p + shift for p in winners
                  if p < left or p >= stop]
    candidates.extend(range(left, end))
    if len(candidates) < k:
        return None
    candidates.sort()
    candidates.sort(key=lambda p: data[items[p]], reverse=True)
    last = candidates[k - 1]
    score = data[items[last]]
    # Every omitted survivor scored below cutoff or tied strictly after
    # the old kth position. Move that tie boundary through the splice.
    boundary = winners[-1]
    if boundary >= stop:
        boundary += shift
    elif boundary >= left:
        boundary = end - 1
    if score > cutoff or (score == cutoff and last <= boundary):
        return tuple(candidates[:k])
    return None


class _Stream:
    def __init__(self, score, post, initial, k, capacity):
        self.score = score
        self.post = post
        self.fields = None if initial is None else initial.copy()
        self.k = k
        self.source = _Bank(capacity)
        self.posts = _Bank(capacity)
        self.reads = {}
        self.users = defaultdict(set)
        self.last = None
        self.repeats = 0

    def _unlink(self, keys):
        for key in keys:
            for field in self.reads.pop(key, ()):
                self.users[field].remove(key)

    def _value(self, key, keep, used):
        fields = self.fields
        if fields is None:
            raw = self.score(key)
        elif not keep:
            raw = self.score(key, fields.__getitem__)
        else:
            observed = set()

            def read(field):
                observed.add(field)
                return fields[field]

            raw = self.score(key, read)
            if observed:
                self.reads[key] = observed
                for field in observed:
                    self.users[field].add(key)

        answer = used.get(raw)
        if answer is None:
            answer = self.posts.data.get(raw)
            if answer is None:
                answer = self.post(raw)
            used[raw] = answer
        return answer

    def _repair(self, dirty, used):
        """Reobserve dependencies even on a tie. Can the old reply change?"""
        data = self.source.data
        refresh = False
        prefix = None
        for key in dirty:
            old = data[key]
            new = data[key] = self._value(key, True, used)
            if old == new or refresh:
                continue
            if self.last is None or self.k is None:
                refresh = True
                continue
            items, previous_keys, winners, cutoff = self.last
            if key not in previous_keys:
                # It can only occur inside the new edit window.
                continue
            best = max(old, new)
            if best > cutoff:
                refresh = True
            elif best == cutoff:
                if prefix is None:
                    prefix = set(items[:winners[-1] + 1])
                refresh = key in prefix
        return refresh

    def apply(self, items, changes):
        bank = self.source
        if not bank.capacity:
            if changes:
                self.fields.update(changes)
            read = None if self.fields is None else self.fields.__getitem__
            values = dict.fromkeys(items)
            used = {}
            for key in values:
                raw = self.score(key) if read is None else self.score(key, read)
                answer = used.get(raw)
                if answer is None:
                    used[raw] = answer = self.post(raw)
                values[key] = answer
            return _reply(items, values, self.k)

        last = self.last
        same = last is not None and last[0] == items
        if same:
            # Apply these credits in bulk only when the batch changes.
            if self.repeats < 2:
                self.repeats += 1
            if not changes:
                return last[2]
        elif self.repeats:
            bank.reward(last[1], self.repeats)
            self.repeats = 0

        used = {}
        refresh = False
        keys = last[1] if same else dict.fromkeys(items)
        if changes:
            dirty = set()
            for field, value in changes.items():
                if self.fields[field] != value:
                    self.fields[field] = value
                    dirty.update(self.users.get(field, ()))
            if dirty:
                self._unlink(dirty)
                absent = {x for x in dirty if x not in keys}
                if absent:
                    bank.forget(absent)
                    dirty.difference_update(absent)
                refresh = self._repair(dirty, used)

        data = bank.data
        spill = False
        if same:
            if used:
                self.posts.commit(used)
            if not refresh:
                return last[2]
        else:
            fits = last is not None and len(items) <= bank.capacity
            missing, room, retired = bank.reserve(keys, fits)
            if retired and self.reads:
                self._unlink(retired)
            if missing:
                spill = missing > room
                for key in keys:
                    answer = data.get(key)
                    if answer is None:
                        answer = self._value(key, room > 0, used)
                        if room:
                            data[key] = answer
                            room -= 1
                    if spill:
                        keys[key] = answer
                if spill:
                    data = keys
            if used:
                self.posts.commit(used)

        result = None
        if last is not None and self.k is not None and not refresh:
            result = _splice(last, items, data, self.k)
        if result is None:
            result = _reply(items, data, self.k)
        if not spill and len(items) <= bank.capacity:
            cutoff = None if self.k is None else data[items[result[-1]]]
            self.last = items, keys, result, cutoff
        else:
            self.last = None
        return result


def make(score, post, initial, k, capacity):
    return _Stream(score, post, initial, k, capacity)
