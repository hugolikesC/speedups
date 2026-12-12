"""Exact compact JSON snapshots with separate name and version caches."""

from json import JSONEncoder
from json.encoder import encode_basestring_ascii as _quote
from operator import itemgetter


_encode = JSONEncoder(
    ensure_ascii=True, separators=(",", ":"), allow_nan=False, check_circular=False
).encode
_SAVE_LIMIT = 64 * 1024
_BATCH = 64


def _one(value):
    if type(value) is str:
        return _quote(value).encode("ascii")
    if type(value) is int:
        return str(value).encode("ascii")
    if value is None:
        return b"null"
    if value is True:
        return b"true"
    if value is False:
        return b"false"
    return _encode(value).encode("ascii")


def _fill(cache, missing, values):
    # Sampling chooses a strategy only. Both paths handle mixed types.
    if len(missing) < 5 or type(values[next(iter(missing))]) not in (dict, list):
        for key in missing:
            cache[key] = _one(values[key])
        return

    keys = tuple(missing)
    for start in range(0, len(keys), _BATCH):
        group = keys[start:start + _BATCH]
        # Share one encoder call. The adjacent unescaped quotes force an
        # empty string token. The following float cannot occur in a payload.
        items = [None, "", 0.0] * len(group)
        items[::3] = [values[key] for key in group]
        del items[-2:]
        chunks = _encode(items).encode("ascii").split(b',"",0.0,')
        chunks[0] = chunks[0][1:]      # remove the outer [
        chunks[-1] = chunks[-1][:-1]  # remove the outer ]
        cache.update(zip(group, chunks, strict=True))


class _Encoder:
    __slots__ = (
        "_prefix", "_select", "_ids", "_active", "_payload", "_peak", "_parts", "_saved"
    )

    def __init__(self):
        self._prefix = {}
        self._select = None
        self._ids = ()
        self._active = set()
        self._peak = 0
        self._payload = {}
        self._parts = []
        self._saved = None

    def _layout(self, table):
        # Keep a position-independent spelling even for the first name.
        old = self._prefix
        self._prefix = {
            name: old.get(name) or f'],[{_quote(name)},'.encode("ascii")
            for name in sorted(table)
        }
        self._select = itemgetter(*self._prefix)
        self._ids = ()  # identical IDs under renamed keys must still rejoin
        parts = [b""] * (2 * len(table) + 1)
        parts[:-1:2] = self._prefix.values()
        parts[0] = b"[" + parts[0][2:]
        parts[-1] = b"]]\n"
        self._parts = parts

    def _refresh(self, active, values):
        previous = self._active
        missing = active - previous if previous else active
        count = len(active)
        if len(missing) == count:
            self._payload = {}
            self._peak = count
        elif 2 * count < self._peak:
            # Even a gradual reduction must eventually free spare dict capacity.
            self._payload = {key: self._payload[key] for key in active - missing}
            self._peak = count
        else:
            for key in previous - active:
                del self._payload[key]
            if count > self._peak:
                self._peak = count
        if missing:
            _fill(self._payload, missing, values)
        self._active = active

    def encode(self, table, values):
        """Consume one complete snapshot and return immutable ASCII bytes."""
        size = len(table)
        if not size:
            if self._ids:
                self.__init__()
            return b"[]\n"

        ids = None
        if size == len(self._ids):
            # Finding every previous key at equal cardinality proves set equality.
            try:
                ids = self._select(table)
            except KeyError:
                pass
        if ids is None:
            self._layout(table)
            ids = self._select(table)
        if size == 1:  # itemgetter returns a scalar for one key
            ids = (ids,)
        if ids == self._ids:
            return self._saved if self._saved is not None else b"".join(self._parts)

        active = set(ids)
        if active != self._active:
            self._refresh(active, values)

        # Every alias references the same bytes, including on the cold path.
        if size == 1:
            self._parts[1] = self._payload[ids[0]]
        else:
            self._parts[1::2] = itemgetter(*ids)(self._payload)
        result = b"".join(self._parts)
        self._ids = ids
        self._saved = result if len(result) <= _SAVE_LIMIT else None
        return result


def make():
    """Start an independent stream whose version IDs have stable JSON bytes."""
    return _Encoder()
