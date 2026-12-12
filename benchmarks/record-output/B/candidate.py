"""Snapshot JSON with cached name layout and bulk encoding of missing versions."""

from json import JSONEncoder
from operator import itemgetter


def _encoder(separator):
    # The input domain is acyclic and bounded in depth.
    return JSONEncoder(ensure_ascii=True, separators=(separator, ":"),
                       check_circular=False, allow_nan=False).encode


_dump = _encoder(",")
_dump_names = _encoder(",\0],[")
_dump_flat = _encoder("\0")
_CONTAINERS = {dict, list}
_CUT = ',"",0.0,'


def _layout(names):
    # Names are all strings. Only the injected separators contain raw NUL.
    # The even slots hold the punctuation, escaped names and final newline.
    text = _dump_names(names)
    parts = [None] * (2 * len(names) + 1)
    parts[::2] = ("[" + text[:-1] + ",\0]]\n").split("\0")
    return parts


def _fill(cache, missing, values):
    if not missing:
        return
    if len(missing) == 1:
        key = next(iter(missing))
        cache[key] = _dump(values[key])
        return

    keys = tuple(missing)
    payloads = itemgetter(*keys)(values)
    if _CONTAINERS.isdisjoint(map(type, payloads)):
        pieces = _dump_flat(payloads).split("\0")
    else:
        # Separate adjacent values by two synthetic items. The consecutive
        # unescaped quotes in _CUT must delimit an empty string, followed by
        # the float token 0.0. Input numbers are integers, even inside arrays.
        framed = [None, "", 0.0] * len(keys)
        framed[::3] = payloads
        del framed[-2:]
        pieces = _dump(framed).split(_CUT)
    pieces[0] = pieces[0][1:]
    pieces[-1] = pieces[-1][:-1]
    cache.update(zip(keys, pieces, strict=True))


def _lookup(names):
    if len(names) == 1:
        return lambda table: (table[names[0]],)
    return itemgetter(*names)


class _Encoder:
    def __init__(self):
        self.names = self.ids = ()
        self.lookup = self.parts = None
        self.live = set()
        self.cache = {}
        self.output = b"[]\n"

    def encode(self, table, values):
        n = len(table)
        if not n:
            if self.ids:
                self.__init__()
            return self.output

        # Equal size and a successful lookup of every old name prove that
        # the sorted order is unchanged, even if insertion order differs.
        ids = None
        if n == len(self.ids):
            try:
                ids = self.lookup(table)
            except KeyError:
                pass
            else:
                if ids == self.ids:
                    return self.output
        if ids is None:
            self.names = sorted(table)
            self.lookup = _lookup(self.names)
            ids = self.lookup(table)
            self.parts = None

        live = set(ids)
        if live != self.live or self.cache is None:
            missing = live - self.live
            direct = bool(self.ids) and len(live) == n and 2 * len(missing) > n
            if direct and self.cache and len(missing) < n:
                # A few large, unchanged values can dominate the entire output.
                shared = sum(len(self.cache[v]) for v in live - missing)
                direct = 2 * shared < len(self.output)
            if direct:
                # Emit one array directly. No partial index survives this branch.
                rows = list(zip(self.names, map(values.__getitem__, ids)))
                self.output = (_dump(rows) + "\n").encode("ascii")
                self.ids, self.live = ids, live
                self.cache = self.parts = None
                return self.output

            if self.cache is None or len(missing) == len(live):
                self.cache = {}
                missing = live
            elif len(self.live) > 2 * len(live):
                self.cache = {v: self.cache[v] for v in self.live & live}
            else:
                for v in self.live - live:
                    del self.cache[v]
            _fill(self.cache, missing, values)
            self.live = live

        if self.parts is None:
            self.parts = _layout(self.names)
        if n == 1:
            self.parts[1] = self.cache[ids[0]]
        else:
            self.parts[1::2] = itemgetter(*ids)(self.cache)
        self.ids = ids
        self.output = "".join(self.parts).encode("ascii")
        return self.output


def make():
    """Create a fresh encoder for one stream."""
    return _Encoder()
