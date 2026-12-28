"""Exact vocabulary rankings for a stream of complete byte strings."""

from bisect import bisect_left, insort
from collections import Counter
from itertools import chain


_BLOCK = 1024
_MIN = _BLOCK // 4
_EDIT_LIMIT = 32


def make(vocabulary, k):
    """Return an independent callable for successive documents."""
    return _Ranking(vocabulary, k).apply


class _Ranking:
    def __init__(self, vocabulary, k):
        # Internal IDs start at one so filtering out failed lookups keeps ID 1.
        self.ids = {token: i for i, token in enumerate(vocabulary, 1)}
        self.longest = max(map(len, vocabulary))
        self.table = bytes(
            c if 48 <= c <= 57 or 65 <= c <= 90 or 97 <= c <= 122 or c == 95
            else 32 for c in range(256)
        )
        self.k = k
        self.shift = len(vocabulary).bit_length()
        self.mask = (1 << self.shift) - 1
        self.previous = b""
        self.parts = ()
        self.seams = ()
        self.counts = Counter()
        self.order = []
        self.answer = tuple(range(k))

    def _fragment(self, raw):
        """Keep raw bytes, edge offsets and the IDs between two separators."""
        words = raw.translate(self.table)
        first = words.find(b" ")
        if first < 0:
            return raw, -1, 0, ()
        after = words.rfind(b" ") + 1
        # A digit-leading run can never match a vocabulary entry.
        core = tuple(filter(None, map(self.ids.get, words[first:after].split())))
        return raw, first, after, core

    def _partition(self, doc):
        """Place unchanged fragments in order, covering all gaps with fresh ones."""
        parts = []
        added = []
        removed = []

        def gap(start, end):
            while start < end:
                stop = start + _BLOCK if end - start > _BLOCK + _MIN else end
                piece = self._fragment(doc[start:stop])
                parts.append(piece)
                added.append(piece[3])
                start = stop

        old_size = len(self.previous)
        net = len(doc) - old_size
        oldpos = cursor = displacement = kept = 0
        # A large shrink will force a full recount even with perfect matches.
        if len(doc) >= _MIN and len(doc) * 2 > old_size:
            for piece in self.parts:
                raw = piece[0]
                size = len(raw)
                pos = -1
                if size >= _MIN:
                    # The last accepted displacement predicts a position at or
                    # beyond cursor. The net displacement can point backwards.
                    guess = oldpos + displacement
                    tail = oldpos + net
                    if doc.startswith(raw, guess):
                        pos = guess
                    elif tail >= cursor and tail != guess and doc.startswith(raw, tail):
                        pos = tail
                    else:
                        pos = doc.find(raw, max(cursor, guess - _BLOCK),
                                       guess + size + _BLOCK)
                if pos < 0:
                    removed.append(piece[3])
                else:
                    if cursor < pos:
                        gap(cursor, pos)
                    parts.append(piece)
                    kept += size
                    cursor = pos + size
                    displacement = pos - oldpos
                oldpos += size
        gap(cursor, len(doc))
        return tuple(parts), added, removed, kept

    def _edges(self, doc, parts):
        """Resolve each run outside a fragment core exactly once."""
        hits = []
        longest = self.longest
        lookup = self.ids.get
        start = offset = 0
        for raw, first, after, _ in parts:
            if first >= 0:
                end = offset + first
                if 0 < end - start <= longest:
                    hit = lookup(doc[start:end])
                    if hit is not None:
                        hits.append(hit)
                start = offset + after
            offset += len(raw)
        if 0 < offset - start <= longest:
            hit = lookup(doc[start:offset])
            if hit is not None:
                hits.append(hit)
        return tuple(hits)

    def _sort(self):
        # The low bits encode the ID. Every positive count gives a negative key.
        self.order = sorted(i - (count << self.shift)
                            for i, count in self.counts.items())

    def _adjust(self, added, removed, seams):
        """Apply net changes and say whether the old answer needs refreshing."""
        delta = Counter(chain.from_iterable(added))
        debit = Counter(chain.from_iterable(removed))
        if seams != self.seams:
            delta.update(seams)
            debit.update(self.seams)
        delta.subtract(debit)
        changes = [(i, d) for i, d in delta.items() if d]
        if not changes:
            return False
        counts = self.counts
        if len(changes) > _EDIT_LIMIT:
            for i, d in changes:
                counts[i] += d
                if not counts[i]:
                    del counts[i]
            self._sort()
            return True

        order = self.order
        cutoff = order[self.k - 1] if len(order) >= self.k else 0
        dirty = False
        for i, d in changes:
            old = counts[i]
            new = old + d
            if old:
                key = i - (old << self.shift)
                dirty |= key <= cutoff
                order.pop(bisect_left(order, key))
            if new:
                counts[i] = new
                key = i - (new << self.shift)
                dirty |= key <= cutoff
                insort(order, key)
            else:
                del counts[i]
        return dirty

    def _top(self):
        k = self.k
        result = [(key & self.mask) - 1 for key in self.order[:k]]
        if len(result) < k:
            # At least k - len(order) of the first k IDs have zero count.
            for i in range(1, k + 1):
                if i not in self.counts:
                    result.append(i - 1)
                    if len(result) == k:
                        break
        return tuple(result)

    def apply(self, document):
        if document == self.previous:
            return self.answer
        parts, added, removed, kept = self._partition(document)
        seams = self._edges(document, parts)
        if 2 * kept <= len(self.previous):
            self.counts = Counter(chain.from_iterable(p[3] for p in parts))
            self.counts.update(seams)
            self._sort()
            dirty = True
        else:
            dirty = self._adjust(added, removed, seams)
        self.previous = document
        self.parts = parts
        self.seams = seams
        if dirty:
            self.answer = self._top()
        return self.answer
