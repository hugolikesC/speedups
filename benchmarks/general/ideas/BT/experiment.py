"""Online exact frequencies for immutable streams of one-byte categories."""

from collections import Counter
from functools import cache
from itertools import repeat


def direct(data, keys):
    return tuple(map(data.count, keys))


def _fill(table, data):
    # Fill in place: even an active map over the lazy table sees every key.
    table.update(zip(range(256), repeat(0)))
    table.update(Counter(data))
    return table


def eager(data):
    return _fill({}, data).__getitem__


class _Lazy(dict):
    __slots__ = ("data", "limit")

    def __init__(self, data, limit):
        self.data = data
        self.limit = limit

    def __missing__(self, key):
        if len(self) == self.limit:
            _fill(self, self.data)
            self.data = None
            return self[key]
        value = self.data.count(key)
        self[key] = value
        return value


class Online:
    """Prices are lookup premium, miss surcharge, fixed build, build per byte."""

    __slots__ = ("_read", "_left", "_lazy", "_data")

    def __init__(self, data, prices):
        premium, extra, fixed, rate = prices
        n = len(data)
        gap = n - premium
        self._read = data.count
        self._data = data
        self._left = (fixed + rate * n) // gap if gap > 0 else None
        self._lazy = n + extra <= 2 * gap

    def apply(self, keys):
        left = self._left
        if left is not None and keys:
            if self._lazy:
                # Inspect only the first nonempty batch and at most 512 keys.
                if (left < 256 and len(keys) > left and
                        len(set(keys[:2 * (left + 1)])) > left):
                    table = _fill({}, self._data)
                else:
                    table = _Lazy(self._data, left)
            elif len(keys) <= left:
                self._left = left - len(keys)
                return tuple(map(self._read, keys))
            else:
                table = _fill({}, self._data)
            self._read = table.__getitem__
            self._left = self._data = None
        return tuple(map(self._read, keys))


# The remaining definitions are a differential demonstration, not the hot path.
class _Trace(bytes):
    """Count whole count() calls and histogram input passes in a second run."""
    scans = builds = 0

    def count(self, key):
        self.scans += 1
        return super().count(key)

    def __iter__(self):
        self.builds += 1
        return super().__iter__()


def compare(data, batches, prices):
    want = [direct(data, keys) for keys in batches]
    index = eager(data)
    memo = cache(data.count)
    online = Online(data, prices)
    trace = _Trace(data)
    counted = Online(trace, prices)
    saved = []
    for keys, answer in zip(batches, want):
        assert tuple(map(index, keys)) == tuple(map(memo, keys)) == answer
        assert counted.apply(keys) == answer
        saved.append(online.apply(keys))
    del online, counted
    assert saved == want
    q = sum(map(len, batches))
    u = memo.cache_info().misses
    assert u == len(set(b"".join(batches))) and trace.builds <= 1
    return q, u, trace.scans, trace.builds


def main():
    prices = (32, 256, 2048, 32)  # sensitivity example, not measured prices
    page = bytes(range(256)) * 16
    jobs = (
        ("text", b"id,name\n" * 2048, [b",\n\t"] * 64),
        ("palette", page, [bytes(range(256))]),
        ("stations", bytes(range(32)) * 256, [bytes([k]) for k in range(128)]),
        ("packet", bytes(range(16)), [b"\x00\x01"] * 32),
        ("one-hot", bytes(range(128)), [b"x"] * 65),
        ("edge", page, [bytes([k]) for k in range(33)]),
        ("cold", page, [b"x"]),
    )
    print("case n batches queries distinct scans builds scan_bytes build_bytes")
    for name, data, batches in jobs:
        q, u, scans, builds = compare(data, batches, prices)
        n = len(data)
        print(name, n, len(batches), q, u, scans, builds, n * scans, n * builds)
    print("rate limit scans builds (256 separate keys, n=4096)")
    singletons = [bytes([k]) for k in range(256)]
    for rate in (8, 32, 128, 256):
        model = (32, 256, 2048, rate)
        limit = (model[2] + rate * len(page)) // (len(page) - model[0])
        _, _, scans, builds = compare(page, singletons, model)
        print(rate, limit, scans, builds)


if __name__ == "__main__":
    main()
