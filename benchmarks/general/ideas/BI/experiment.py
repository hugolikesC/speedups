"""Online range products over editable sequences. Run directly for the demo."""

from bisect import bisect_left, bisect_right
from collections import Counter
from itertools import chain, islice

_WIDTH = 64


def _scan(values, lo, hi, op, c):
    c["scan"] += hi - lo
    c["fold_ops"] += hi - lo - 1
    out = values[lo]
    for k in range(lo + 1, hi):
        out = op(out, values[k])
    return out


class Direct:
    """A flat list and a left fold."""

    def __init__(self, items, op, empty):
        self.items, self.op, self.empty = list(items), op, empty
        self.c = Counter(setup=len(items))

    def fold(self, lo, hi):
        if lo == hi:
            return self.empty
        return _scan(self.items, lo, hi, self.op, self.c)

    def splice(self, lo, hi, items):
        if hi - lo != len(items):
            self.c["shift_items"] += len(self.items) - hi
        self.c["write_items"] += len(items)
        self.c["drop_items"] += hi - lo
        self.items[lo:hi] = items


class _Page:
    def __init__(self, cells):
        self.cells = cells
        self.rows = {}  # key 0 is the whole product, positive keys are splits
        self.slots = 0


def _pack(parts, size):
    """Balance the new pages, including the last one, without a flat copy."""
    count = (size + _WIDTH - 1) // _WIDTH
    source = chain.from_iterable(parts)
    return [_Page(tuple(islice(source, (i + 1) * size // count - i * size // count)))
            for i in range(count)]


class Online:
    """Admit disjoint sparse table rows online and grow only as needed."""

    def __init__(self, items, op, empty, *, partial=True):
        self.op, self.empty = op, empty
        self.partial = partial
        self.pages = _pack((items,), len(items))
        self.c = Counter(setup=len(items), setup_pages=len(self.pages))
        self._cuts()

    def _cuts(self):
        self.cuts = [0]
        for page in self.pages:
            self.cuts.append(self.cuts[-1] + len(page.cells))

    def splice(self, lo, hi, items):
        if lo == hi and not items:
            return
        c = self.c
        a = bisect_right(self.cuts, lo) - 1
        b = bisect_left(self.cuts, hi)
        c["search"] += 2
        pre, post = lo - self.cuts[a], self.cuts[b] - hi
        parts = [items]
        if pre:
            parts.insert(0, self.pages[a].cells[:pre])
        if post:
            parts.append(self.pages[b - 1].cells[-post:])
        c["fragment"] += pre + post
        size = pre + len(items) + post
        if 0 < size < _WIDTH // 2:
            if a:
                a -= 1
                parts.insert(0, self.pages[a].cells)
                size += len(parts[0])
            elif b < len(self.pages):
                parts.append(self.pages[b].cells)
                b += 1
                size += len(parts[-1])

        for i in range(a, b):
            page = self.pages[i]
            c["drop_items"] += len(page.cells)
            c["drop_slots"] += page.slots
            c["drop_keys"] += len(page.rows)
        new = _pack(parts, size)
        c["write_items"] += size
        c["new_pages"] += len(new)
        c["drop_pages"] += b - a
        if len(new) != b - a:
            c["shift_pages"] += len(self.pages) - b
        self.pages[a:b] = new
        self._cuts()
        c["recut"] += len(self.cuts)

    def _piece(self, page, lo, hi):
        a, op, c = page.cells, self.op, self.c
        n = hi - lo
        if n <= 2 or (not self.partial and n != len(a)):
            return _scan(a, lo, hi, op, c)
        rows = page.rows
        c["probe"] += 1
        if n == len(a):
            # A direct visit already computes this exact product.
            try:
                saved = rows[0]
            except KeyError:
                out = _scan(a, lo, hi, op, c)
                rows[0] = out
                c["put"] += 1
                c["store"] += 1
                page.slots += 1
                return out
            c["read"] += 1
            return saved

        # The highest differing bit identifies the unique straddled split.
        half = 1 << ((lo ^ (hi - 1)).bit_length() - 1)
        p = (hi - 1) & -half
        row = rows.get(p, 0)
        if isinstance(row, int):
            # Prior excess scan work, compared with this scan's extra stores.
            c["decide"] += 1
            c["put"] += 1
            if row < n:
                rows[p] = row + 2 * n - 4
                return _scan(a, lo, hi, op, c)
            x, y = a[p - 1], a[p]
            left, right = [x], [y]
            rows[p] = left, right
            old = 0
            c["builds"] += 1
        else:
            left, right = row
            old = len(left) + len(right)
            x = left[min(p - lo, len(left)) - 1]
            y = right[min(hi - p, len(right)) - 1]
            c["read"] += 2

        # Prepend on the left, append on the right. Keep new tips in locals.
        if p - lo > len(left):
            for i in range(p - len(left) - 1, lo - 1, -1):
                x = op(a[i], x)
                left.append(x)
        if hi - p > len(right):
            for i in range(p + len(right), hi):
                y = op(y, a[i])
                right.append(y)
        added = len(left) + len(right) - old
        if added:
            page.slots += added
            c["build_input"] += added
            c["build_ops"] += added if old else added - 2
            c["store"] += added
        c["indexed_ops"] += 1
        return op(x, y)

    def fold(self, lo, hi):
        if lo == hi:
            return self.empty
        i = bisect_right(self.cuts, lo) - 1
        self.c["search"] += 1
        while True:
            self.c["pieces"] += 1
            base = self.cuts[i]
            part = self._piece(self.pages[i], max(lo - base, 0),
                               min(hi, self.cuts[i + 1]) - base)
            if base <= lo:
                result = part
            else:
                result = self.op(result, part)
                self.c["bridge_ops"] += 1
            if self.cuts[i + 1] >= hi:
                return result
            i += 1


# Three monoids. In all of them op(a, b) applies a before b.
def motion(a, b):
    x, y, t = a
    u, v, s = b
    dx, dy = ((u, v), (-v, u), (-u, -v), (v, -u))[t]
    return x + dx, y + dy, (t + s) % 4


def stock(a, b):
    d, lo, hi = a
    e, low, high = b
    return d + e, min(high, max(low, lo + e)), min(high, max(low, hi + e))


def words(a, b):
    if not a or not b:
        return a or b
    return a[0], b[1], a[2] + b[2] - int(a[1] and b[0])


def _front_edits(pattern):
    # Every selection has distinct endpoints inside the same surviving page.
    for i in range(256):
        if i % 32 == 0:
            yield 0, 0, pattern[:3]
        base = 512 + 3 * (1 + i // 32)
        yield base + i % 16, base + 48 + i // 16


def _windows(pattern):
    for i in range(128):
        if i % 8 == 0:
            p = 141 + 37 * (i // 8)
            yield p, p + 2, pattern[i % 5:i % 5 + 2]
        yield i * 11 % 227, 720 + i * 17 % 300


def _selections(pattern):
    for i in range(192):
        if i % 16 == 0:
            yield 107, 110, pattern[:5]
        p = 153 + 2 * (1 + i // 16) + (13 * i) % 512
        yield p, p + 6 + (19 * i) % 241


def _cold(pattern):
    for p in range(0, 1024, 64):
        yield p + 1, p + 63


def _churn(pattern):
    for i in range(64):
        yield 15, 48
        yield 1, 63
        yield 32, 33, (pattern[i % len(pattern)],)


def counts(c):
    calls = sum(c[k] for k in ("fold_ops", "bridge_ops", "indexed_ops", "build_ops"))
    units = calls + c["scan"] + c["build_input"] + c["read"] + c["store"]
    return calls, units


def _demo(name, pattern, op, empty, trace):
    data = (pattern * (1024 // len(pattern) + 1))[:1024]
    flat = Direct(data, op, empty)
    whole = Online(data, op, empty, partial=False)
    online = Online(data, op, empty)
    queries = edits = 0
    for event in trace(pattern):
        if len(event) == 3:
            flat.splice(*event)
            whole.splice(*event)
            online.splice(*event)
            edits += 1
        else:
            x, y, z = flat.fold(*event), whole.fold(*event), online.fold(*event)
            if x != y or x != z:
                raise AssertionError((name, event, x, y, z))
            queries += 1
    for engine in (whole, online):
        if tuple(flat.items) != tuple(chain.from_iterable(p.cells for p in engine.pages)):
            raise AssertionError("final sequence mismatch")
    print(name, "queries", queries, "edits", edits)
    for label, engine in (("flat", flat), ("whole", whole), ("online", online)):
        c = engine.c
        calls, units = counts(c)
        print(label, "calls", calls, "units", units, dict(sorted(c.items())))


def demo():
    moves = ((2, 0, 0), (0, 0, 1), (2, 0, 0), (0, -1, 3), (0, 0, 1))
    ledger = tuple((d, max(0, d), min(40, 40 + d)) for d in (7, -3, -3, 16, -24, 1, 4))
    text = tuple((b, b, int(b)) for b in (ch != " " for ch in "ab  c ddd "))
    _demo("drawing", moves, motion, (0, 0, 0), _front_edits)
    _demo("inventory", ledger, stock, (0, 0, 40), _windows)
    _demo("text", text, words, (), _selections)
    _demo("one-pass", text, words, (), _cold)
    _demo("churn", moves, motion, (0, 0, 0), _churn)


if __name__ == "__main__":
    demo()
