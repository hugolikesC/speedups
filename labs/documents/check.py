"""End-to-end, fault-injection and differential checks. Run with assertions."""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from random import Random
from threading import Event

if __package__:
    from . import test_cache, test_chunking, test_indexed, test_splice, test_workloads
    from .cache import CacheConflict, SQLiteCache
    from .reuse import Edit, Layout, MemoryCache, Policy, layout, patch, process
    from .workloads import category_index, transform, workloads
else:
    import test_cache, test_chunking, test_indexed, test_splice, test_workloads
    from cache import CacheConflict, SQLiteCache
    from reuse import Edit, Layout, MemoryCache, Policy, layout, patch, process
    from workloads import category_index, transform, workloads


MODES = ("fixed", "anchor", "cdc", "paragraph")
NS = b"html-v1"


def rejects(error, action):
    try:
        action()
    except error:
        return
    raise AssertionError(f"expected {error.__name__}")


def validate(revision, data, worker=transform):
    plan, stats = revision.layout, revision.stats
    plan.verify(data)
    blocks = list(plan.blocks())
    assert b"".join(blocks) == data
    assert blocks == [b.decode().encode() for b in blocks]
    assert list(revision.outputs()) == [worker(b) for b in blocks]
    assert revision.join() == worker(data)
    assert stats.input_bytes == len(data)
    assert stats.occurrences == len(blocks)
    assert stats.distinct == len(set(blocks))
    assert stats.calls + stats.cache_hits == stats.distinct
    assert 0 <= stats.processed_bytes <= stats.input_bytes
    assert stats.reused_bytes == len(data)-stats.processed_bytes
    assert stats.aligned_bytes == plan.aligned_bytes


def core():
    p = Policy("fixed", 1, 4, 4)
    raw = b"abcdwxyzabcdwxyzabcd"
    calls = []
    def worker(x):
        calls.append(x)
        return b"" if x == b"wxyz" else x.upper()

    # A mapping may expose normalized bytes over different stored bytes.
    class Lines(dict):
        def __getitem__(self, key):
            return super().__getitem__(key).replace(b"\r\n", b"\n")

        def items(self):
            return ((k, self[k]) for k in self)

    for cache in (MemoryCache(), SQLiteCache(":memory:")):
        cache.put_many(b"lines", {b"k": b"line\n"})
        cache.put_many(b"lines", Lines({b"k": b"line\r\n"}))
        rejects(CacheConflict, lambda: cache.put_many(
            b"lines", Lines({b"extra": b"new", b"k": b"other\r\n"})))
        assert cache.get_many(b"lines", [b"k", b"extra"]) == {b"k": b"line\n"}

        calls.clear()
        rev = process(raw, worker, policy=p, namespace=b"caps", cache=cache)
        assert calls == [b"abcd", b"wxyz"]
        assert rev.layout.order == (0, 1, 0, 1, 0)
        assert list(rev.outputs()) == [b"ABCD", b"", b"ABCD", b"", b"ABCD"]
        assert rev.join() == b"ABCD"*3 and rev.stats.processed_bytes == 8
        calls.clear()
        warm = process(raw, worker, policy=p, namespace=b"caps", cache=cache)
        assert warm.values == rev.values and not calls and warm.stats.cache_hits == 2
        other = process(raw, bytes.lower, policy=p, namespace=b"lower", previous=warm, cache=cache)
        assert other.join() == raw and other.stats.calls == 2
        assert not cache.get_many(b"absent", [b"abcd"])
        rejects(CacheConflict, lambda: cache.put_many(
            b"caps", {b"new": b"x", b"abcd": b"wrong"}))
        assert not cache.get_many(b"caps", [b"new"])
        if isinstance(cache, SQLiteCache):
            cache.close()

    def bad(block):
        if block == b"wxyz":
            raise ArithmeticError("intentional failure")
        return block
    for fn, exception in ((bad, ArithmeticError), (lambda _: "str", TypeError)):
        cache = MemoryCache()
        rejects(exception, lambda: process(raw, fn, namespace=NS, cache=cache, policy=p))
        assert cache.get_many(NS, [b"abcd", b"wxyz"]) == {}

    # The dependency makes completion order differ from input order.
    clock = Event()
    def reordered(block):
        if block == b"abcd":
            if not clock.wait(timeout=5):
                raise AssertionError("executor stalled")
        else:
            clock.set()
        return block[::-1]
    with ThreadPoolExecutor(2) as pool:
        rev = process(raw, reordered, namespace=b"reverse-per-block", policy=p, executor=pool)
        assert rev.join() == b"dcbazyxwdcbazyxwdcba"
        failed = MemoryCache()
        rejects(ArithmeticError, lambda: process(
            raw, bad, namespace=NS, policy=p, cache=failed, executor=pool))
        assert not failed.get_many(NS, [b"abcd"])

    for invalid in (b"\x80", b"\xf0\x90", b"word\xed\xa0\x80"):
        for mode in MODES:
            calls.clear()
            rejects(UnicodeDecodeError, lambda: process(
                invalid, worker, namespace=NS, policy=Policy(mode, 1, 2, 4)))
            assert not calls
    rejects(ValueError, lambda: process(b"x", transform, namespace=b""))
    rejects(ValueError, lambda: Policy("missing"))
    rejects(ValueError, lambda: Policy(lookahead=-1))
    for wrong in (Layout(p, (b"a",), (1,), 0), Layout(p, (b"a",), (), 0),
                  Layout(p, (b"a", b"a"), (0,), 0), Layout(p, (b"a",), (0,), -1)):
        rejects(ValueError, lambda: wrong.verify(b"a"))
    rejects(UnicodeDecodeError, lambda: Layout(
        p, (b"\xc3", b"\xa9"), (0, 1), 2).verify("é".encode()))
    for mode in MODES:
        empty = process(b"", worker, policy=Policy(mode), namespace=NS)
        assert not empty.layout.order and empty.join() == b"" and empty.stats.calls == 0


def edit_cases():
    p = Policy("cdc", 2, 7, 11)
    src = "A😀abc文e\u0301🧪".encode()
    v = process(src, transform, namespace=NS, policy=p)
    for edits in (
        [Edit(-1, 0, b"")], [Edit(1, 3, b"")], [Edit(2, 5, b"")],
        [Edit(0, len(src)+1, b"")], [Edit(5, 6, b""), Edit(1, 5, b"")],
        [Edit(0, 6, b""), Edit(5, 7, b"")], [Edit(0, 1, b"\xff")],
    ):
        rejects(ValueError, lambda: patch(v, edits, transform, namespace=NS))
    rejects(TypeError, lambda: patch(v, [Edit(0, 0, "str")], transform, namespace=NS))
    rejects(TypeError, lambda: patch(v, [Edit(True, 1, b"")], transform, namespace=NS))
    w = patch(v, [Edit(1, 5, b""), Edit(5, 5, b"X"), Edit(5, 5, b"Y")],
              transform, namespace=NS)
    validate(w, src[:1]+b"XY"+src[5:])
    w = patch(v, [Edit(0, len(src), b"")], transform, namespace=NS)
    validate(w, b"")
    validate(patch(w, [Edit(0, 0, src)], transform, namespace=NS), src)
    validate(patch(v, [], category_index, namespace=b"categories"), src, category_index)


def randomized():
    rng = Random(701)
    symbols = "ab<>\r\n\u0301ßü字🍐\u200d"
    def text(n):
        return "".join(rng.choices(symbols, k=n))
    checked = 0
    for mode in MODES:
        for window in (0, 1, 8):
            for mx in (4, 19, 97):
                p = Policy(mode, max(1, mx//4), mx//2, mx, window)
                start = text(120)
                cache = MemoryCache()
                old = process(start.encode(), transform, namespace=NS, policy=p, cache=cache)
                for _ in range(20):
                    a, b, c, d = sorted(rng.choices(range(len(start)+1), k=4))
                    first, second = text(rng.randrange(12)), text(rng.randrange(16))
                    offsets = [len(start[:i].encode()) for i in (a, b, c, d)]
                    edits = [Edit(*offsets[:2], first.encode()), Edit(*offsets[2:], second.encode())]
                    fresh = start[:a]+first+start[b:c]+second+start[d:]
                    data = fresh.encode()
                    diff = patch(old, edits, transform, namespace=NS)
                    nxt = process(data, transform, namespace=NS, policy=p, previous=old, cache=cache)
                    validate(diff, data)
                    validate(nxt, data)
                    assert diff.join() == nxt.join()
                    start, old = fresh, diff
                    checked += 2
    return checked


def histories():
    count = 0
    for name, versions in workloads().items():
        for mode in MODES:
            p = Policy(mode)
            prev = None
            all_seen = set()
            cache = MemoryCache()
            for data in versions:
                rev = process(data, transform, policy=p, namespace=NS, previous=prev, cache=cache)
                validate(rev, data)
                fresh = set(rev.layout.unique)-all_seen
                assert rev.stats.calls == len(fresh)
                assert rev.stats.processed_bytes == sum(map(len, fresh))
                if prev and name == "long_insertion":
                    assert rev.stats.processed_bytes < len(data)//4
                all_seen.update(rev.layout.unique)
                prev = rev
                count += 1
    return count


def main():
    if not __debug__:
        raise RuntimeError("enable Python assertions for checks")
    print("Chunker checks", test_chunking.run())
    print("SQLite tests", test_cache.run())
    test_workloads.run()
    test_splice.run()
    print("Edit and snapshot splice checks passed")
    print("Fixed-stride record edits", test_indexed.run())
    core()
    edit_cases()
    print("Randomized edit and realignment comparisons", randomized())
    print("Full revision comparisons", histories())
    print("All document checks passed")


if __name__ == "__main__":
    main()
