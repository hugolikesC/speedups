"""Exact JSON snapshots from complete edit notifications."""

from bisect import bisect_left
from json import JSONDecoder, JSONEncoder
from json.encoder import encode_basestring_ascii as _quote


_dump = JSONEncoder(ensure_ascii=True, separators=(",", ":"),
                    allow_nan=False, check_circular=False).encode
_decode = JSONDecoder().raw_decode
_EDGE = b'],["'
_PAGE = 32


def _one(key, value):
    if type(value) is int:
        literal = str(value)
    elif type(value) is str:
        literal = _quote(value)
    elif value is None:
        literal = "null"
    elif type(value) is bool:
        literal = "true" if value else "false"
    else:
        return _dump((key, value))[2:-1].encode("ascii")
    return (_quote(key)[1:] + "," + literal).encode("ascii")


def _partition(names, rows):
    return [dict(zip(names[i:i + _PAGE], rows[i:i + _PAGE]))
            for i in range(0, len(names), _PAGE)]


class _Encoder:
    __slots__ = ("_cold", "_pages", "_ends", "_chunks", "_size", "_answer",
                 "_framed", "_grace")

    def __init__(self):
        self._cold = {}
        self._size = 0
        self._answer = b"[]\n"
        self._pages = self._ends = self._chunks = None
        self._framed = False
        self._grace = False

    def _full(self, changes, order=None):
        # Defer all row indexing until a later frame needs an old value.
        if order is None:
            order = dict.fromkeys(sorted(changes))
        data = _dump([(k, changes[k]) for k in order])
        self._answer = (data + "\n").encode("ascii")
        self._cold = order
        self._size = len(order)
        self._pages = self._ends = self._chunks = None
        self._framed = False
        self._grace = False
        return self._answer

    def _split(self, data, count, framed=False):
        # Neither pattern overlaps itself. Allow one extra occurrence so
        # a false boundary always rejects the split.
        edge = b'],null,["' if framed else _EDGE
        parts = data.split(edge, count)
        if len(parts) == count:
            suffix = 3 if data.endswith(b"\n") else 2
            parts[0] = parts[0][3:]
            parts[-1] = parts[-1][:-suffix]
            return parts

        # Recover offsets only. Decoded strings can collapse distinct raw
        # surrogate spellings, so always use the original bytes and raw keys.
        self._framed = True
        text = data.decode("ascii")
        parts = []
        start = 1
        gap = 6 if framed else 1  # ,null, or a single comma
        for _ in range(count):
            _, end = _decode(text, start)
            parts.append(data[start + 2:end - 1])
            start = end + gap
        return parts

    def _writes(self, changes):
        count = len(changes)
        if count < 3:
            return [_one(k, v) for k, v in changes.items()]
        if self._framed:
            pairs = [None] * (2 * count - 1)
            pairs[::2] = changes.items()
        else:
            pairs = list(changes.items())
        return self._split(_dump(pairs).encode("ascii"), count, self._framed)

    def _install(self, pages, bodies=None):
        self._pages = pages
        self._ends = [next(reversed(page)) for page in pages]
        if len(pages) == 1:
            self._chunks = None
            return
        chunks = [_EDGE] * (2 * len(pages) + 1)
        chunks[0], chunks[-1] = b'[["', b']]\n'
        if bodies is None:
            bodies = [_EDGE.join(page.values()) for page in pages]
        chunks[1::2] = bodies
        self._chunks = chunks

    def _resize(self):
        # Preserve unchanged chunks when splitting or dropping a single page.
        pages, bodies = [], []
        for i, page in enumerate(self._pages):
            if not page:
                continue
            if len(page) > 2 * _PAGE:
                split = _partition(list(page), list(page.values()))
                pages.extend(split)
                bodies.extend(_EDGE.join(p.values()) for p in split)
            else:
                pages.append(page)
                bodies.append(self._chunks[2 * i + 1])
        self._install(pages, bodies)

    def _emit(self):
        if self._chunks is None:
            body = _EDGE.join(self._pages[0].values())
            self._answer = b"".join((b'[["', body, b']]\n'))
        else:
            self._answer = b"".join(self._chunks)
        return self._answer

    def _bulk(self, changes, removed, parts):
        # A burst of edits benefits from one dictionary update and one sort
        # at most. Replacing existing dictionary entries preserves order.
        rows = self._pages[0]
        for page in self._pages[1:]:
            rows.update(page)
        for k in removed:
            if k not in changes:
                rows.pop(k, None)
        prior = len(rows)
        rows.update(zip(changes, parts))
        if len(rows) > prior:
            rows = {k: rows[k] for k in sorted(rows)}
        elif len(rows) < self._size:
            rows = dict(rows)
        self._size = len(rows)
        self._install([rows])
        return self._emit()

    def _patch(self, changes, removed, parts):
        # Route every edit using the old upper bounds, then update the bounds.
        pages, ends = self._pages, self._ends
        dirty = {}  # page number -> whether any new name needs sorting
        n = self._size
        for k in removed:
            if k in changes:
                continue
            i = bisect_left(ends, k)
            if i < len(pages) and pages[i].pop(k, None) is not None:
                n -= 1
                dirty.setdefault(i, False)
        for k, part in zip(changes, parts):
            i = bisect_left(ends, k)
            if i == len(pages):
                i -= 1
            page = pages[i]
            old = page.get(k)
            if old is None:
                n += 1
                dirty[i] = True
            elif old == part:
                continue
            else:
                dirty.setdefault(i, False)
            page[k] = part

        if not dirty:
            return self._answer
        rebuild = (n * 2 < self._size or
                   (len(pages) > 1 and len(pages) * _PAGE > 3 * n))
        self._size = n
        resize = False
        for i, added in dirty.items():
            page = pages[i]
            if added:
                pages[i] = page = {k: page[k] for k in sorted(page)}
            if not page or len(page) > 2 * _PAGE:
                resize = True
            elif not rebuild:
                ends[i] = next(reversed(page))
                if self._chunks is not None:
                    self._chunks[2 * i + 1] = _EDGE.join(page.values())
        if rebuild:
            rows = {}
            for page in pages:
                rows.update(page)
            self._install(_partition(list(rows), list(rows.values())))
        elif resize:
            self._resize()
        return self._emit()

    def apply(self, changes, removed):
        n = self._size
        m = len(changes)
        cold = self._cold
        if not m and not removed:
            return self._answer
        if not n:
            return self._full(changes) if m else self._answer
        if m == 1 and not removed and cold is None:
            key, value = next(iter(changes.items()))
            i = bisect_left(self._ends, key)
            if i < len(self._pages):
                page = self._pages[i]
                if len(page) <= 2 * _PAGE and key in page:
                    part = _one(key, value)
                    if page[key] == part:
                        return self._answer
                    page[key] = part
                    if self._chunks is not None:
                        self._chunks[2 * i + 1] = _EDGE.join(page.values())
                    return self._emit()
        if not m and cold is not None and cold.keys().isdisjoint(removed):
            return self._answer

        # Counts can rule out full replacement but never establish it.
        if m + len(removed) >= n:
            if cold is not None and m == n and cold.keys() == changes.keys():
                return self._full(changes, cold)
            cover = changes.keys()
            if removed:
                cover = set(removed)
                if cold is not None and cold.keys() <= cover:
                    return self._full(changes)
                cover.update(changes)
            if cold is not None:
                complete = cold.keys() <= cover
            else:
                complete = all(p.keys() <= cover for p in self._pages)
            if complete:
                return self._full(changes)

        # Above one write per nominal page, prefer a bulk update. With
        # removals, keep local sorting longer to avoid a global reorder.
        bulk = m >= 4 and m * _PAGE >= (3 * n if removed else n)
        if cold is not None:
            rows = self._split(self._answer, n)
            if bulk:
                self._pages = [dict(zip(cold, rows))]
            else:
                self._install(_partition(list(cold), rows))
            self._cold = None
        parts = self._writes(changes)
        # One light frame between two bursts should not cause two reindexes.
        if bulk or self._grace:
            answer = self._bulk(changes, removed, parts)
            self._grace = bulk and self._size > 2 * _PAGE
            return answer
        return self._patch(changes, removed, parts)


def make():
    """Return an independent encoder with an initially empty snapshot."""
    return _Encoder()
