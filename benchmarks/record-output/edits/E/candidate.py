"""A whole-row JSON cache driven only by explicit edits."""

from bisect import bisect_left
from json import JSONEncoder
from json.encoder import encode_basestring_ascii as _quote


_encode = JSONEncoder(
    ensure_ascii=True, separators=(",", ":"), allow_nan=False, check_circular=False
).encode
_BATCH = 64
_MIN_GROUP = 5


def _row(name, value):
    """Encode a complete [name,value] row including its following comma."""
    if type(value) is str:
        text = _quote(value)
    elif type(value) is int:
        text = str(value)
    elif value is None:
        text = "null"
    elif type(value) is bool:
        text = "true" if value else "false"
    else:
        return (_encode((name, value)) + ",").encode("ascii")
    return f"[{_quote(name)},{text}],".encode("ascii")


def _groupable(changes):
    # The sample affects cost only. Both paths handle mixed types.
    return (
        len(changes) >= _MIN_GROUP
        and type(next(iter(changes.values()))) in (dict, list)
    )


def _group(pairs):
    # Put a float followed by an empty string after every complete row.
    # This marker cannot occur in a valid payload, even inside strings.
    items = [None, 0.0, ""] * len(pairs)
    items[::3] = pairs
    items.append(None)  # ensure the last marker has a following comma
    chunks = _encode(items).encode("ascii").split(b'0.0,"",')
    chunks.pop()  # discard the final null and closing bracket
    chunks[0] = chunks[0][1:]  # opening bracket of the temporary array
    return chunks


def _rows(names, changes):
    if not _groupable(changes):
        return [_row(k, changes[k]) for k in names]
    rows = []
    for start in range(0, len(names), _BATCH):
        keys = names[start:start + _BATCH]
        rows.extend(_group([(k, changes[k]) for k in keys]))
    return rows


class _Encoder:
    __slots__ = ("_names", "_parts", "_answer")

    def __init__(self):
        self._names = []
        self._parts = [b"[", b"]\n"]
        self._answer = b"[]\n"

    def _merge(self, changes, removed):
        # One rebuild avoids repeatedly shifting the same range of pointers.
        index = dict(zip(self._names, self._parts[1:-1], strict=True))
        for key in removed:
            if key not in changes:
                index.pop(key, None)
        dirty = len(index) != len(self._names)
        keys = list(changes)
        for key, row in zip(keys, _rows(keys, changes), strict=True):
            if index.get(key) != row:
                index[key] = row
                dirty = True
        if dirty:
            self._names = sorted(index)
            self._parts[1:-1] = [index[k] for k in self._names]
        return dirty

    def apply(self, changes, removed):
        """Apply removals before writes and return the full immutable answer."""
        if not (changes or removed):
            return self._answer
        names, parts = self._names, self._parts
        if not names:
            if not changes:
                return self._answer
            self._names = sorted(changes)
            parts[1:1] = _rows(self._names, changes)
        elif len(changes) + len(removed) > _BATCH:
            if not self._merge(changes, removed):
                return self._answer
        else:
            dirty = False
            for key in removed:
                if key in changes:  # the write wins
                    continue
                i = bisect_left(names, key)
                if i < len(names) and names[i] == key:
                    names.pop(i)
                    parts.pop(i + 1)
                    dirty = True
            # Grouped rows follow the same insertion order as changes.items().
            packed = iter(_group(changes.items())) if _groupable(changes) else None
            for key, value in changes.items():
                row = next(packed) if packed is not None else _row(key, value)
                i = bisect_left(names, key)
                if i < len(names) and names[i] == key:
                    if parts[i + 1] == row:
                        continue
                    parts[i + 1] = row
                else:
                    names.insert(i, key)
                    parts.insert(i + 1, row)
                dirty = True
            if not dirty:
                return self._answer

        if self._names:
            # Omit just the final comma without copying the last row.
            tail = parts[-2]
            parts[-2] = memoryview(tail)[:-1]
            try:
                self._answer = b"".join(parts)
            finally:
                parts[-2] = tail
        else:
            self._answer = b"[]\n"
        return self._answer


def make():
    """Create one independent, initially empty stream."""
    return _Encoder()
