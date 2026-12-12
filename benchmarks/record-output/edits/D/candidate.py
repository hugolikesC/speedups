"""Repair sorted JSON snapshots with byte ranges from the previous result."""

from bisect import bisect_left, bisect_right
from itertools import accumulate, chain
from json import JSONDecoder, JSONEncoder
from json.encoder import encode_basestring_ascii as _quote
from math import isqrt


_decode = JSONDecoder().raw_decode
_encode = JSONEncoder(ensure_ascii=True, check_circular=False,
                      separators=(",", ":"), allow_nan=False).encode
_MARK = ("", 10**18 + 1)
_SEP = b',' + _encode(_MARK).encode("ascii") + b','
_MIN_PAGE = 48
_EMPTY = b"[]\n"


def _one(name, value):
    if type(value) is str:
        return ('[' + _quote(name) + ',' + _quote(value) + ']').encode("ascii")
    if type(value) is int:
        return ('[' + _quote(name) + ',' + str(value) + ']').encode("ascii")
    return _encode((name, value)).encode("ascii")


def _rows(keys, changes):
    if len(keys) < 4:
        return [_one(k, changes[k]) for k in keys]
    # No valid input contains the separator. The adjacent unescaped quotes
    # force a real empty string, followed by an out-of-domain integer.
    batch = [_MARK] * (2 * len(keys) - 1)
    batch[::2] = [(k, changes[k]) for k in keys]
    rows = _encode(batch).encode("ascii").split(_SEP)
    rows[0] = rows[0][1:]
    rows[-1] = rows[-1][:-1]
    return rows


def _pages(items, size):
    return [items[i:i + size] for i in range(0, len(items), size)]


class _Encoder:
    def __init__(self):
        self.cache = None
        self.cache_peak = 0
        self.n = 0
        self.data = _EMPTY
        self._index([], [])

    def _index(self, names, widths):
        # Bound both the number of pages and the local prefix to sum.
        self.size = max(_MIN_PAGE, isqrt(len(names)))
        self.names = _pages(names, self.size)
        self.widths = _pages(widths, self.size)
        self.totals = list(map(sum, self.widths))
        self.first = [page[0] for page in self.names]

    def _install(self, names, rows):
        self.n = len(names)
        # Charge every row for one delimiter, including the final bracket.
        self._index(names, [len(row) + 1 for row in rows])
        if rows:
            rows[0] = b"[" + rows[0]
            rows[-1] += b"]\n"
            self.data = b",".join(rows)
        else:
            self.data = _EMPTY
        return self.data

    def _full(self, changes):
        # A complete overwrite needs no old bytes. Encode whole pages, and
        # defer their per-row widths until a later edit needs them.
        chunks = [b"["]
        totals = []
        for page in self.names:
            chunk = _encode([(k, changes[k]) for k in page]).encode("ascii")
            totals.append(len(chunk) - 1)
            chunks.extend((memoryview(chunk)[1:-1], b","))
        chunks[-1] = b"]\n"
        self.data = b"".join(chunks)
        self.totals = totals
        self.widths = [None] * len(totals)
        self.cache = None
        return self.data

    def _measure(self, page, base):
        # Decode only to find end positions in one ASCII page. Never infer
        # keys or rebuild payloads from decoded values.
        text = self.data[base + 1:base + self.totals[page]].decode("ascii")
        widths = []
        start = 0
        for _ in self.names[page]:
            end = _decode(text, start)[1]
            widths.append(end - start + 1)
            start = end + 1
        self.widths[page] = widths
        return widths

    def _trim_cache(self):
        # Do not keep a large, mostly empty dictionary after a long shrink.
        if self.cache is not None:
            count = len(self.cache)
            if 4 * count < self.cache_peak:
                self.cache = None
            elif count > self.cache_peak:
                self.cache_peak = count

    def _dense(self, changes, removed, touched):
        # Materialize a row cache only on wide partial rewrites. On its first
        # use recover unchanged rows by byte position, measuring lazy pages.
        cache = self.cache
        if cache is None:
            cache = {}
            old = self.data
            at = 0
            for page, names in enumerate(self.names):
                widths = self.widths[page] or self._measure(page, at)
                for name, width in zip(names, widths):
                    if name not in touched:
                        cache[name] = old[at + 1:at + width]
                    at += width
            self.cache = cache
            self.cache_peak = 0
        else:
            for key in removed:
                cache.pop(key, None)
        keys = list(changes)
        cache.update(zip(keys, _rows(keys, changes)))
        self._trim_cache()
        if not removed and len(cache) == self.n:
            names = list(chain.from_iterable(self.names))
        else:
            names = sorted(cache)
        return self._install(names, list(map(cache.__getitem__, names)))

    def _single(self, key, row):
        page = max(0, bisect_right(self.first, key) - 1)
        names = self.names[page]
        i = bisect_left(names, key)
        if i == len(names) or names[i] != key:
            return self._patch((key,), (row,))
        base = sum(self.totals[:page])
        widths = self.widths[page] or self._measure(page, base)
        start = base + sum(widths[:i]) + 1
        size = widths[i] - 1
        delta = len(row) - size
        data = self.data
        if not delta and data.startswith(row, start):
            return data
        if delta:
            widths[i] += delta
            self.totals[page] += delta
        if self.cache is not None:
            self.cache[key] = row
        old = memoryview(data)
        self.data = b"".join((old[:start], row, old[start + size:]))
        return self.data

    def _resize(self, structural):
        size = self.size
        for page in sorted(structural, reverse=True):
            names, widths = self.names[page], self.widths[page]
            events = structural[page]
            if len(events) > size:
                # Many new keys can occupy one gap. Avoid quadratic insertion.
                by_key = dict(zip(names, widths))
                for _, key, width in events:
                    if width:
                        by_key[key] = width
                    else:
                        del by_key[key]
                names = self.names[page] = sorted(by_key)
                widths = self.widths[page] = [by_key[k] for k in names]
            else:
                for i, key, width in events:
                    if width:
                        names.insert(i, key)
                        widths.insert(i, width)
                    else:
                        names.pop(i)
                        widths.pop(i)
            if not names or len(names) > 2 * size:
                groups = _pages(widths, size)
                self.names[page:page + 1] = _pages(names, size)
                self.widths[page:page + 1] = groups
                self.totals[page:page + 1] = map(sum, groups)
        self.first = [page[0] for page in self.names]

    def _patch(self, keys, rows):
        # Work right to left. Every width to the left of an edit is still
        # original. Structural changes wait until all positions are known.
        data = self.data
        old = memoryview(data)
        cursor = len(data) - 2
        output = [b"]\n"]
        structural = {}
        bases = list(accumulate(self.totals, initial=0)) if len(keys) >= 8 else None
        for key, row in zip(reversed(keys), reversed(rows)):
            page = max(0, bisect_right(self.first, key) - 1)
            names = self.names[page]
            i = bisect_left(names, key)
            exists = i < len(names) and names[i] == key
            if not exists and row is None:
                continue
            base = bases[page] if bases else sum(self.totals[:page])
            widths = self.widths[page] or self._measure(page, base)
            start = base + sum(widths[:i])
            end = start + widths[i] if exists else start
            width = len(row) + 1 if row is not None else 0
            if exists and width == widths[i] and data.startswith(row, start + 1):
                continue

            if self.cache is not None:
                if row is None:
                    del self.cache[key]
                else:
                    self.cache[key] = row
            # Each old interval excludes its delimiters. A comma after
            # each piece in this reverse list becomes a leading separator.
            if cursor > end:
                output.extend((old[end + 1:cursor], b","))
            if row is not None:
                output.extend((row, b","))
            cursor = start

            delta = width - (end - start)
            if delta:
                self.totals[page] += delta
                if exists and width:
                    widths[i] = width
                else:
                    self.n += 1 if width else -1
                    structural.setdefault(page, []).append((i, key, width))

        if cursor == len(data) - 2 and len(output) == 1:
            return data
        if structural:
            self._resize(structural)

        if cursor:
            output.extend((old[1:cursor], b","))
        if len(output) == 1:
            self.cache = None
            self.data = _EMPTY
        else:
            output[-1] = b"["
            output.reverse()
            self.data = b"".join(output)
        if structural:
            self._trim_cache()
            self._balance()
        return self.data

    def _balance(self):
        size = self.size
        fragmented = len(self.names) > 2 + 4 * self.n // size
        too_small = self.n > 4 * size * size
        too_large = size > _MIN_PAGE and self.n * 4 < size * size
        if fragmented or too_small or too_large:
            base = 0
            for page, widths in enumerate(self.widths):
                if widths is None:
                    self._measure(page, base)
                base += self.totals[page]
            self._index(list(chain.from_iterable(self.names)),
                        list(chain.from_iterable(self.widths)))

    def apply(self, changes, removed):
        """Apply deletions, then writes, and emit the full sorted ASCII document."""
        if not changes and (not removed or not self.n):
            return self.data
        if not self.n:
            keys = sorted(changes)
            self.cache = None
            return self._install(keys, _rows(keys, changes))
        if len(changes) == 1 and not removed:
            name, value = next(iter(changes.items()))
            return self._single(name, _one(name, value))

        # Equal cardinality alone cannot establish that the keys match.
        if len(changes) == self.n and self.n >= 12:
            # Look up each old raw key. Mutation waits until all succeed.
            try:
                return self._full(changes)
            except KeyError:
                pass

        threshold = max(12, self.n // 16)
        if len(changes) + len(removed) >= threshold:
            touched = changes.keys() | removed if removed else changes
            if len(touched) >= self.n:
                covered = set(touched).issuperset(chain.from_iterable(self.names))
                if covered:
                    self.cache = None
                    keys = sorted(changes)
                    return self._install(keys, _rows(keys, changes))
            if len(touched) >= threshold:
                return self._dense(changes, removed, touched)
        if removed:
            writes = list(changes)
            operations = dict.fromkeys(removed)
            operations.update(zip(writes, _rows(writes, changes)))
            keys = sorted(operations)
            rows = [operations[k] for k in keys]
        else:
            keys = sorted(changes)
            rows = _rows(keys, changes)
        return self._patch(keys, rows)


def make():
    """Create one independent, initially empty snapshot encoder."""
    return _Encoder()
