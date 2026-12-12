"""Full ASCII JSON from batched edits to a sorted name-to-value mapping."""

from bisect import bisect_left
from json import JSONEncoder
from operator import itemgetter


def _encoder(separator):
    return JSONEncoder(ensure_ascii=True, allow_nan=False, check_circular=False,
                       separators=(separator, ":")).encode


_dump = _encoder(",")
_names = _encoder(",\0],[")
_flat = _encoder("\0")
_CONTAINERS = {dict, list}
_MARK = 10**18 + 1
_CUT = ',"",' + str(_MARK) + ","
_PAGE = 64


def _pack(values):
    """Encode one or more values with one call to the standard encoder."""
    if len(values) == 1:
        return [_dump(values[0])]
    if _CONTAINERS.isdisjoint(map(type, values)):
        # There are no nested separators. String contents cannot emit raw NUL.
        pieces = _flat(values).split("\0")
    else:
        # Two adjacent unescaped quotes after a comma delimit an empty string.
        # Only the inserted item can then supply the out-of-range integer.
        frame = [None, "", _MARK] * len(values)
        frame[::3] = values
        del frame[-2:]
        pieces = _dump(frame).split(_CUT)
    pieces[0] = pieces[0][1:]
    pieces[-1] = pieces[-1][:-1]
    return pieces


class _Encoder:
    def __init__(self):
        self.keys = []
        self.parts = []
        self.fetch = self.slots = self.pages = None
        self.reply = b"[]\n"

    def _join(self):
        self.pages = None
        self.reply = "".join(self.parts).encode("ascii")
        return self.reply

    def _reset(self, items, encoded=False):
        """Install all names in raw string order, with payloads in odd slots."""
        if not items:
            self.__init__()
            return self.reply
        keys = self.keys = sorted(items)
        n = len(keys)
        self.slots = None
        self.fetch = itemgetter(*keys) if n > 1 else None
        values = self.fetch(items) if n > 1 else (items[keys[0]],)
        parts = self.parts = [None] * (2 * n + 1)
        parts[::2] = ("[" + _names(keys)[:-1] + ",\0]]\n").split("\0")
        parts[1::2] = values if encoded else _pack(values)
        return self._join()

    def _rebuild(self, changes, removed, texts):
        # Old payloads are already exact JSON. Reinstall all current writes
        # even if some slots were updated before encountering a new name.
        items = dict(zip(self.keys, self.parts[1::2]))
        for name in removed:
            items.pop(name, None)
        items.update(zip(changes, texts, strict=True))
        return self._reset(items, encoded=True)

    def _patch_pages(self, touched):
        # Cache adjacent fragments together to avoid revisiting all records
        # on the next small replacement. The final page includes the suffix.
        parts = self.parts
        stride = 2 * _PAGE
        if self.pages is None:
            self.pages = ["".join(parts[i:i + stride]).encode("ascii")
                          for i in range(0, len(parts), stride)]
        else:
            for page in touched:
                i = page * stride
                self.pages[page] = "".join(parts[i:i + stride]).encode("ascii")
        self.reply = b"".join(self.pages)
        return self.reply

    def apply(self, changes, removed):
        if not changes and not removed:
            return self.reply
        keys, parts = self.keys, self.parts
        n, count = len(keys), len(changes)
        if not n:
            return self._reset(changes)

        if count == 1 and not removed:
            key = next(iter(changes))
            i = bisect_left(keys, key)
            if i < n and keys[i] == key:
                j = 2 * i + 1
                text = _dump(changes[key])
                if parts[j] == text:
                    return self.reply
                parts[j] = text
                if n >= 2 * _PAGE:
                    return self._patch_pages((i // _PAGE,))
                return self._join()

        if count == n and n > 1:
            # Equal size and successful lookup prove every old name is written.
            # Same-frame removals cannot change that result.
            if self.fetch is None:
                self.fetch = itemgetter(*keys)
            try:
                values = self.fetch(changes)
            except KeyError:
                pass
            else:
                batch = _pack(values)
                if parts[1::2] == batch:
                    return self.reply
                parts[1::2] = batch
                return self._join()
        if len(removed) >= n and set(removed).issuperset(keys):
            return self._reset(changes)

        texts = _pack(tuple(changes.values())) if count else ()
        touched = set() if n >= 2 * _PAGE and count * _PAGE <= n else None
        dirty = False
        if count + len(removed) <= 16:
            # Splice a bounded number of rows directly. The first name opens
            # the outer array with [[. Each later name starts with ],[.
            shape = False
            for name in removed:
                if name in changes:
                    continue
                i = bisect_left(keys, name)
                if i < len(keys) and keys[i] == name:
                    del keys[i]
                    del parts[2 * i:2 * i + 2]
                    if i == 0 and keys:
                        parts[0] = "[" + parts[0][2:]
                    shape = True
            for name, text in zip(changes, texts, strict=True):
                i = bisect_left(keys, name)
                j = 2 * i
                if i == len(keys) or keys[i] != name:
                    if not i and keys:
                        parts[0] = "]," + parts[0][1:]
                    head = ("],[" if i else "[[") + _dump(name) + ","
                    keys.insert(i, name)
                    parts[j:j] = head, text
                    shape = True
                elif parts[j + 1] != text:
                    parts[j + 1] = text
                    dirty = True
                    if touched is not None:
                        touched.add(i // _PAGE)
            if shape:
                if not keys:
                    self.__init__()
                    return self.reply
                self.fetch = self.slots = None
                return self._join()
        else:
            if self.slots is None:
                self.slots = dict(zip(keys, range(1, 2 * n, 2)))
            slots = self.slots
            if any(k not in changes and k in slots for k in removed):
                return self._rebuild(changes, removed, texts)
            for name, text in zip(changes, texts, strict=True):
                j = slots.get(name)
                if j is None:
                    return self._rebuild(changes, removed, texts)
                if parts[j] != text:
                    parts[j] = text
                    dirty = True
                    if touched is not None:
                        touched.add(j // (2 * _PAGE))

        if not dirty:
            return self.reply
        if touched is not None:
            return self._patch_pages(touched)
        return self._join()


def make():
    """Create an independent empty stream."""
    return _Encoder()
