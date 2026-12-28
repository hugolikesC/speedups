"""Bounded online mapping and ranking with reversible dependency groups."""

from heapq import nlargest
from itertools import islice


def _rank(scores, k):
    size = len(scores)
    if k == 1:
        return (scores.index(max(scores)),)
    if 8 * k <= size:
        best = max(scores)
        if scores.count(best) >= k:
            find = scores.index
            result = []
            start = 0
            for _ in range(k):
                pos = find(best, start)
                result.append(pos)
                start = pos + 1
            return tuple(result)
        return tuple(nlargest(k, range(size), key=scores.__getitem__))
    return tuple(sorted(range(size), key=scores.__getitem__, reverse=True)[:k])


class _Group:
    __slots__ = ("names", "keys", "before", "undo")

    def __init__(self, names, keys):
        self.names = names
        self.keys = keys
        self.before = None
        self.undo = None


def _reader(fields, seen):
    add = seen.add

    def read(name):
        add(name)
        return fields[name]

    return read


class _Kernel(dict):
    """The dictionary contains projected scores only, one per source key."""

    def __init__(self, score, post, initial, k, capacity):
        super().__init__()
        self._score = score
        self._post = post
        self._k = k
        self._cap = capacity
        self._memo = {}
        self._fields = None if initial is None else initial.copy()
        self._seen = set()
        if initial is not None:
            self._read = (_reader(self._fields, self._seen) if capacity
                          else self._fields.__getitem__)
        self._groups = {}
        self._watch = {}
        self._frame = self._reply = self._active = self._prefix = None

    def _install(self, names, keys):
        group = self._groups[names] = _Group(names, keys)
        for name in names:
            self._watch.setdefault(name, set()).add(group)

    def _detach(self, group):
        del self._groups[group.names]
        for name in group.names:
            bucket = self._watch[name]
            bucket.remove(group)
            if not bucket:
                del self._watch[name]

    def __missing__(self, key):
        if self._fields is None:
            raw = self._score(key)
        else:
            raw = self._score(key, self._read)
            if self._seen:
                names = frozenset(self._seen)
                self._seen.clear()
                group = self._groups.get(names)
                if group is None:
                    self._install(names, [key])
                else:
                    # No previous state has been certified for this new member.
                    group.before = group.undo = None
                    group.keys.append(key)

        value = self._memo.get(raw)
        if value is None:
            value = self._memo[raw] = self._post(raw)
        self[key] = value
        return value

    def _matters(self, undo, cutoff):
        """Only called for a fixed ordered frame, with the old cutoff."""
        for key, old in undo.items():
            if key not in self._active:
                continue
            if cutoff is None:
                return True
            best = max(old, self[key])
            if best > cutoff:
                return True
            if best == cutoff:
                # A tie after the last winning position is harmless.
                if self._prefix is None:
                    self._prefix = set(islice(self._frame, self._reply[-1] + 1))
                if key in self._prefix:
                    return True
        return False

    def _advance(self, items, changes, same):
        if not self._watch:
            self._fields.update(changes)
            return False
        pending = {}
        for name, value in changes.items():
            old = self._fields[name]
            if old != value:
                self._fields[name] = value
                for group in self._watch.get(name, ()):
                    pending.setdefault(group, {})[name] = old
        if not pending:
            return False

        rebuild = not same
        cutoff = self[items[self._reply[-1]]] if same and self._k else None
        if self._active is None and len(items) <= self._cap:
            self._active = set(items)

        refresh = []
        for group, previous in pending.items():
            back = group.before
            if (back is not None and previous.keys() == back.keys()
                    and all(self._fields[n] == v for n, v in back.items())):
                # Every read in this group sees the other certified state.
                # Invert just the sparse difference of final scores.
                undo = group.undo
                for key, restored in undo.items():
                    undo[key], self[key] = self[key], restored
                group.before = previous
                if not rebuild and undo:
                    rebuild = self._matters(undo, cutoff)
            else:
                # Detach all expired groups before any key can change groups.
                self._detach(group)
                if self._active is None:
                    # Oversized frame. Refill on demand without an active set.
                    for key in group.keys:
                        del self[key]
                else:
                    refresh.append((group, previous))

        active = self._active
        for group, previous in refresh:
            undo = {}
            for key in group.keys:
                if key not in active:
                    del self[key]
                    continue
                old = self[key]
                value = self.__missing__(key)
                if old != value:
                    undo[key] = old

            # Equal membership and signature at both ends are sufficient.
            # Any later addition to this group will cancel the certificate.
            current = self._groups.get(group.names)
            if current is not None and current.keys == group.keys:
                current.before, current.undo = previous, undo
            if not rebuild and undo:
                rebuild = self._matters(undo, cutoff)
        return rebuild

    def _trim_sources(self, items):
        keep = {}
        for key in items:
            keep[key] = self[key]
            if len(keep) == self._cap:
                break
        self.clear()
        self.update(keep)
        if self._groups:
            old = self._groups
            self._groups = {}
            self._watch = {}
            for group in old.values():
                keys = [key for key in group.keys if key in keep]
                if keys:
                    self._install(group.names, keys)

    def apply(self, items, changes):
        same = self._frame == items
        if same and not changes:
            return self._reply
        if not same:
            self._frame = self._reply = self._active = self._prefix = None
        rebuild = bool(changes) and self._advance(items, changes, same)
        if same and not rebuild:
            answer = self._reply
        else:
            scores = tuple(map(self.__getitem__, items))
            answer = scores if self._k is None else _rank(scores, self._k)
            if self._cap and len(items) <= self._cap:
                self._frame, self._reply = items, answer
                self._prefix = None

        if not self._cap:
            self.clear()
            self._memo.clear()
        else:
            if len(self) > self._cap:
                self._trim_sources(items)
            memo = self._memo
            if len(memo) > self._cap:
                # Leave room for new post inputs after a burst of edits.
                tail = islice(reversed(memo), (self._cap + 1) // 2)
                self._memo = {raw: memo[raw] for raw in tail}
        return answer


def make(score, post, initial, k, capacity):
    return _Kernel(score, post, initial, k, capacity)
