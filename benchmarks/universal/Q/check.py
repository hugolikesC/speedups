"""Check generated inputs and compare direct calls with dictionary reuse."""

from collections import Counter
import json
from sys import getsizeof

if __package__:
    from .cases import cases
else:
    from cases import cases


def reference(name, row):
    if name == "q-http-status":
        return int(row.partition(b"\t")[0]) // 100
    if name == "q-icons":
        if len(row) != 269 or not row.startswith(b"P5\n16 16\n255\n"):
            raise AssertionError("unexpected image format")
        counts = Counter(x // 16 for x in row[13:])
        return 16, 16, tuple(counts[i] for i in range(16))
    obj = dict(json.loads(row["manifest"], object_pairs_hook=tuple))
    remaining = row["budget"]
    largest, peak = None, -1
    for path, size in obj["files"]:
        remaining -= size
        if size > peak:
            largest, peak = path, size
    return None if remaining >= 0 else (obj["package"], -remaining, largest)


def size_of(x):
    """Estimate storage conservatively by counting all shared labels each time."""
    if type(x) is list:
        return getsizeof(x, 64 + 16 * len(x)) + sum(map(size_of, x))
    if type(x) is dict:
        return getsizeof(x, 512) + sum(size_of(k) + size_of(v) for k, v in x.items())
    if type(x) in (bytes, str):
        return getsizeof(x, 128 + 4 * len(x))
    return getsizeof(x, 64)


def immutable(x):
    if type(x) is tuple:
        return all(map(immutable, x))
    return x is None or type(x) in (int, str)


def inspect(batch, seen):
    if type(batch) is not list:
        raise AssertionError("factory must return a list")
    size = size_of(batch)
    for row in batch:
        objects = (row, row["manifest"]) if type(row) is dict else (row,)
        for obj in objects:
            if id(obj) in seen:
                raise AssertionError("input shared within or across batches")
            seen.add(id(obj))
    if size >= 16 << 20:
        raise AssertionError("oversized batch")
    return size


def check(seed):
    expected = {"q-http-status": (2048, 1992), "q-icons": (384, 48), "q-manifests": (768, 496)}
    group = list(cases(seed))
    if len(group) != 3 or {case[0] for case in group} != expected.keys():
        raise AssertionError("expected three distinct workloads")
    for (name, fn, make, key), (other, fn2, make2, key2) in zip(group, cases(seed), strict=True):
        a, b, c = make(), make(), make2()
        if name != other or a != b or a != c:
            raise AssertionError("inconsistent seed replay")
        seen = set()
        size = max(inspect(batch, seen) for batch in (a, b, c))
        target = [reference(name, row) for row in c]
        direct = [fn(row) for row in a]
        cache, reused = {}, []
        for row, twin in zip(b, c, strict=True):
            k = row if key is None else key(row)
            control = twin if key2 is None else key2(twin)
            if k != control or hash(k) != hash(control):
                raise AssertionError("inconsistent key")
            if k not in cache:
                cache[k] = fn(row)
            reused.append(cache[k])
        if (len(a), len(cache)) != expected[name] or direct != target or reused != target:
            raise AssertionError(name)
        if not all(map(immutable, direct)) or [fn2(row) for row in c] != target:
            raise AssertionError("invalid or unstable answer")
        if a != c or b != c or c != make():
            raise AssertionError("mutated input")
        print(name, len(a), "rows,", len(cache), "keys,", size, "estimated bytes")


if __name__ == "__main__":
    for sample in (17, -8191, 466427):
        check(sample)
