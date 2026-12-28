"""Exact vocabulary rankings over complete, immutable byte snapshots."""

from bisect import bisect_left, insort
from collections import Counter
from heapq import nsmallest


# Preserve the whole run, including any leading digits. No legal vocabulary
# entry can equal a run that starts with a digit.
_RUN = b"ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz_0123456789"
_TABLE = bytes(i if i in _RUN else 32 for i in range(256))
_RESERVE = 16
_BATCH_LIMIT = 16


def _counts(data):
    return Counter(data.translate(_TABLE).split())


def _interior(old, new):
    """Try one large shifted interior when neither end saves enough work."""
    if len(new) < 4096:
        return None
    margin = len(new) // 32
    span = len(new) - 2 * margin
    room = len(old) - span
    if room < 0 or room > len(new) // 4:
        return None
    # The anchor only proposes a position. Verify every byte of the span.
    pos = old.find(new[margin:margin + 64], 0, room + 64)
    if pos < 0 or not old.startswith(memoryview(new)[margin:-margin], pos):
        return None
    first = new[margin:margin + 256].translate(_TABLE).find(b" ")
    last = new[-margin - 256:-margin].translate(_TABLE).rfind(b" ")
    if first < 0 or last < 0:
        return None
    # Leave both separators in each remaining string so the join is safe.
    start, end = first + 1, span - 256 + last
    return (old[:pos + start] + old[pos + end:],
            new[:margin + start] + new[margin + end:])


def _window(old, new):
    """Return fragments to subtract and add, or None for a full count."""
    a, b = len(old), len(new)
    cap = min(a, b)
    if cap < 512 or 2 * abs(a - b) >= b:
        return None

    # Compare extensions of the known prefix. Allow a small unmatched
    # margin to avoid searching down to a single byte.
    view = memoryview(old)
    left = right = 0
    if new.startswith(view[:64]):
        left, hi = 64, cap
        while hi - left > 64:
            mid = (hi + left) // 2
            if new.startswith(view[left:mid], left):
                left = mid
            else:
                hi = mid - 1

    # For a local edit a single comparison often proves most of the tail.
    # Anchor at the respective ends so length changes require no alignment.
    cap -= left
    guess = cap - 128
    if guess >= 64 and new.endswith(view[a - guess:]):
        right = guess
    elif cap >= 64 and new.endswith(view[a - 64:]):
        right, hi = 64, cap
        while hi - right > 64:
            mid = (hi + right) // 2
            if new.startswith(view[a - mid:a - right], b - mid):
                right = mid
            else:
                hi = mid - 1

    # Stop inside each shared end at a separator. When a run is too long
    # for the local search, give up that entire end rather than cut a token.
    if left and _TABLE[old[left - 1]] != 32:
        start = max(0, left - 256)
        pos = old[start:left].translate(_TABLE).rfind(b" ")
        left = start + pos + 1 if pos >= 0 else 0
    if right and _TABLE[old[a - right]] != 32:
        start = a - right
        pos = old[start:start + 256].translate(_TABLE).find(b" ")
        right = right - pos if pos >= 0 else 0

    if 2 * (a + b - 2 * (left + right)) >= b:
        return _interior(old, new)
    return old[left:a - right], new[left:b - right]


class _Ranking:
    """Order by ID minus count times vocabulary size, smallest key first."""

    def __init__(self, vocabulary, k):
        self.ids = {word: i for i, word in enumerate(vocabulary)}
        self.size = len(vocabulary)
        self.k = k
        self.keep = min(self.size, k + _RESERVE)
        self.previous = None
        self.keys = {}
        self.reply = None

    def _emit(self):
        self.reply = tuple(key % self.size for key in self.front[:self.k])

    def _rebuild(self):
        # A positive count has a negative key. Absent IDs have key = ID.
        keys, keep = self.keys, self.keep
        if len(keys) > 4 * keep:
            front = nsmallest(keep, keys.values())
        else:
            front = sorted(keys.values())[:keep]
        if len(front) < keep:
            for i in range(keep):
                if i not in keys:
                    front.append(i)
                    if len(front) == keep:
                        break
        self.front = front
        self.cut = front[-1]
        self._emit()

    def _replace(self, data):
        counts = _counts(data)
        size, ids = self.size, self.ids
        if len(counts) > len(ids):
            keys = {i: i - n * size for word, i in ids.items()
                    if (n := counts.get(word))}
        else:
            keys = {i: i - n * size for word, n in counts.items()
                    if (i := ids.get(word)) is not None}
        if self.reply is None or keys != self.keys:
            self.keys = keys
            self._rebuild()

    def _edit(self, old_part, new_part):
        delta = _counts(new_part)
        delta.subtract(_counts(old_part))
        front, cut, keys = self.front, self.cut, self.keys
        kth = front[self.k - 1]
        touched = 0
        emit = False
        for word, n in delta.items():
            if not n:
                continue
            i = self.ids.get(word)
            if i is None:
                continue
            before = keys.get(i, i)
            after = before - n * self.size
            if after < 0:
                keys[i] = after
            else:
                del keys[i]

            # The cut is fixed through the batch. Track all keys at or below
            # it, including reserves that can replace a departing winner.
            if before <= cut or after <= cut:
                touched += 1
                if touched > _BATCH_LIMIT:
                    continue  # Finish the score table, then rebuild once.
                if before <= kth or after <= kth:
                    emit = True
                if before <= cut:
                    front.pop(bisect_left(front, before))
                if after <= cut:
                    insort(front, after)

        if touched > _BATCH_LIMIT or len(front) < self.k:
            self._rebuild()
        elif touched:
            if len(front) > self.keep:
                del front[self.keep:]
                self.cut = front[-1]
            if emit:
                self._emit()

    def __call__(self, document):
        old = self.previous
        if old == document:
            return self.reply
        parts = None if old is None else _window(old, document)
        if parts is None:
            self._replace(document)
        else:
            self._edit(*parts)
        self.previous = document
        return self.reply


def make(vocabulary, k):
    """Return an independent online ranking callable."""
    return _Ranking(vocabulary, k)
