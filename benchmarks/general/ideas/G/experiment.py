"""Bounded reuse for ordered range maps. Run directly for cold work counts."""

from itertools import chain, islice


def direct(at, lo, hi):
    """The specification, including the output type and order."""
    return tuple(map(at, range(lo, hi)))


class WindowMap:
    """Map a fixed pure integer-indexed function to immutable values.

    Keep at most two intervals with at most capacity result slots in total.
    Use one instance per source and settings, with serial non-reentrant calls.
    """

    __slots__ = ("_at", "_capacity", "_pages", "_chance")

    def __init__(self, at, capacity=96):
        if type(capacity) is not int or capacity < 0:
            raise ValueError("capacity must be a nonnegative integer")
        self._at = at
        self._capacity = capacity
        self.clear()

    def clear(self):
        self._pages = ()
        self._chance = False

    def __call__(self, lo, hi):
        if hi <= lo:
            return ()
        pages = self._pages
        left = right = None
        for page in pages:
            a, b, values = page
            if b <= lo or hi <= a:
                continue
            if a <= lo and hi <= b:
                out = values if (a == lo and b == hi) else values[lo-a:hi-a]
                if page is not pages[0]:
                    self._pages = (page, pages[0])
                self._chance = True
                return out
            if left is None or a < left[0]:
                left, right = page, left
            else:
                right = page

        hit = left is not None
        if hit:
            out, fresh = self._join(lo, hi, left, right)
            if right is None and left is not pages[0]:
                pages = (left, pages[0])
        else:  # Cold or disjoint. No per-item cache operations.
            out = direct(self._at, lo, hi)
            fresh = True
        if len(out) != hi - lo:
            raise ValueError("at must not raise StopIteration")
        if fresh and len(out) <= self._capacity:
            new = (lo, hi, out)
            protect = self._chance and not hit
            for old in pages:
                pair = self._pair(old, new, protect)
                if pair is not None:
                    pages = pair
                    break
                if protect:  # Spend one chance to decline a disjoint fill.
                    break
            else:
                pages = (new,)
            self._chance = hit
        elif hit:
            self._chance = True
        self._pages = pages
        return out

    def _pair(self, old, new, protect):
        a, b, past = old
        lo, hi, out = new
        if lo <= a and b <= hi:
            return None
        size = len(past) + len(out)
        if size <= self._capacity:
            return (old, new) if protect else (new, old)
        overlap = min(b, hi) - max(a, lo)
        if overlap <= 0 or size - overlap > self._capacity:
            return None
        # Only the union fits. Slice the shorter page's unique end once.
        whole, edge = (new, old) if len(out) >= len(past) else (old, new)
        start, end, values = edge
        if start < whole[0]:
            return whole, (start, whole[0], values[:whole[0]-start])
        return whole, (whole[1], end, values[whole[1]-start:])

    @staticmethod
    def _part(values, start, stop):
        if start == 0 and stop == len(values):
            return values
        if start <= stop - start:
            return islice(values, start, stop)
        # Avoid walking a long unused prefix to fetch a short tail.
        return map(values.__getitem__, range(start, stop))

    def _join(self, lo, hi, left, right):
        parts = []
        fresh = False
        pos = lo
        for page in (left, right):
            if page is None:
                break
            a, b, values = page
            end = min(b, hi)
            if page is left and right is not None:
                # Pages never contain one another. Prefer a prefix of the right.
                end = min(end, right[0])
            if end <= pos:
                continue
            if pos < a:
                parts.append(map(self._at, range(pos, a)))
                fresh = True
                pos = a
            parts.append(self._part(values, pos - a, end - a))
            pos = end
        if pos < hi:
            parts.append(map(self._at, range(pos, hi)))
            fresh = True
        return tuple(chain.from_iterable(parts)), fresh


def cases():
    """Small in-memory inputs shared by all methods. Only the harness builds them."""
    from html import escape
    from struct import Struct, pack

    lines = tuple(f'\titem_{i:03} = "Tea & café"\t<sample>' for i in range(96))

    def excerpt(i):
        text = escape(lines[i].expandtabs(4))
        return f'<pre id="L{i+1}">{text}</pre>\n'.encode("utf-8")

    frame = Struct("<32h")
    pcm = pack("<8192h", *((j * 317 % 65536) - 32768 for j in range(8192)))

    def waveform(i):
        samples = frame.unpack_from(pcm, i * frame.size)
        return min(samples), max(samples), sum(x*x for x in samples)

    rotations = ((2, 0), (3, 1), (5, 3), (7, 2), (10, 9), (14, 6), (21, 18), (28, 11))

    def roster(day):
        return tuple(j for j, (period, offset) in enumerate(rotations)
                     if day % period == offset)

    cheap = tuple(range(256)).__getitem__
    yield "excerpts", excerpt, ((8, 48), (36, 76), (24, 64), (12, 44))
    yield "waveform", waveform, ((108, 156), (0, 256), (106, 154), (114, 148))
    yield "roster", roster, ((28, 70), (35, 42), (70, 112), (112, 154), (27, 69))
    yield "crossing", waveform, ((0, 64), (16, 80), (0, 64), (16, 80))
    yield "once", cheap, ((0, 6),)
    yield "scan", cheap, ((0, 48), (48, 96), (96, 144), (144, 192))
    yield "cycle", cheap, ((0, 8), (8, 16), (16, 24)) * 2
    yield "switch", roster, ((0, 60), (14, 28), (60, 120), (60, 120))
    yield "oversize", cheap, ((0, 97),) * 3
    yield "cheap", cheap, ((0, 48), (32, 80), (64, 112), (96, 144))


def replay(kind, at, requests, capacity=96):
    """Run one cold trace. All instrumentation stays outside the reusable method."""
    from collections import Counter, OrderedDict
    from functools import lru_cache

    c = Counter()

    def counted(i):
        c["work"] += 1
        value = at(i)
        if type(value) is bytes:
            c["bytes"] += len(value)
        return value

    class Observed(WindowMap):
        def _part(self, values, start, stop):
            part = super()._part(values, start, stop)
            if isinstance(part, map):
                c["get"] += stop - start
            else:
                c["iter"] += stop - start
                if isinstance(part, islice):
                    c["skip"] += start
            return part

        def _pair(self, old, new, protect):
            c["keep"] += 1
            return super()._pair(old, new, protect)

        def __call__(self, lo, hi):
            before = self._pages
            out = super().__call__(lo, hi)
            after = self._pages
            if before and lo < hi:
                first = before[0]
                c["probe"] += 1 if first[0] <= lo and hi <= first[1] else len(before)
            c["peak"] = max(c["peak"], sum(len(p[2]) for p in after))
            for page in before:
                if not any(page is p for p in after):
                    c["drop"] += 1
                    c["retire"] += len(page[2])
            for page in after:
                if not any(page is p for p in before):
                    c["add"] += 1
                    if page[2] is not out:
                        c["trim"] += len(page[2])
            if not any(out is p[2] for p in before):
                c["cells"] += len(out)
            return out

    worker = lru_cache(maxsize=capacity)(counted) if kind == "item" else counted

    def plain(lo, hi):
        c["cells"] += max(0, hi - lo)
        return direct(worker, lo, hi)

    if kind == "window":
        run = Observed(counted, capacity)
    elif kind == "guard":
        # An item LRU with the same oversized-scan admission rule.
        store = OrderedDict()
        missing = object()

        def run(lo, hi):
            admit = hi - lo <= capacity

            def get(i):
                value = store.get(i, missing)
                if value is not missing:
                    store.move_to_end(i)
                    return value
                value = counted(i)
                if admit:
                    if len(store) == capacity:
                        store.popitem(last=False)
                        c["drop"] += 1
                        c["retire"] += 1
                    store[i] = value
                    c["add"] += 1
                return value

            out = direct(get, lo, hi)
            c["probe"] += len(out)
            c["cells"] += len(out)
            c["peak"] = max(c["peak"], len(store))
            return out
    elif kind == "whole":
        # Retain as many exact replies as the same slot budget permits.
        store = OrderedDict()
        live = 0

        def run(lo, hi):
            nonlocal live
            n = hi - lo
            if not 0 < n <= capacity:
                return plain(lo, hi)
            key = lo, hi
            c["probe"] += 1
            found = store.get(key)
            if found is not None:
                store.move_to_end(key)
                return found
            out = plain(lo, hi)
            while live + n > capacity:
                removed = len(store.popitem(last=False)[1])
                live -= removed
                c["drop"] += 1
                c["retire"] += removed
            store[key] = out
            live += n
            c["add"] += 1
            c["peak"] = max(c["peak"], live)
            return out
    elif kind in ("direct", "item"):
        run = plain
    else:
        raise ValueError(kind)

    answers, steps = [], []
    for lo, hi in requests:
        start = c["work"]
        answers.append(run(lo, hi))
        steps.append(c["work"] - start)
    if kind == "item":
        info = worker.cache_info()
        c["probe"] = info.hits + info.misses
        c["add"] = info.misses if info.maxsize else 0
        c["drop"] = c["retire"] = c["add"] - info.currsize
        c["peak"] = info.currsize
    return tuple(answers), c, tuple(steps)


def main():
    keys = "work bytes probe keep add drop retire peak cells trim iter skip get".split()
    for name, at, requests in cases():
        baseline = None
        rows = sum(hi - lo for lo, hi in requests)
        distinct = len({i for lo, hi in requests for i in range(lo, hi)})
        print(f"\n{name}   {len(requests)} requests   {rows} rows   {distinct} distinct")
        print("method  " + " ".join(f"{k:>6}" for k in keys) + "   work by request")
        for kind in ("direct", "whole", "item", "guard", "window"):
            answers, c, steps = replay(kind, at, requests)
            if baseline is None:
                baseline = answers
            elif answers != baseline:
                raise AssertionError((name, kind))
            print(f"{kind:8}" + " ".join(f"{c[k]:6}" for k in keys) + f"   {steps}")
    print("\nAll ordered outputs agree.")


if __name__ == "__main__":
    main()
