"""Editable range products tested on signed samples of generation minus demand."""

from collections import Counter
from itertools import chain, repeat
from random import Random

N = 1024
BLOCK = 64
SEEDS = (37, 83)
ZERO = (0, 0, 0, 0)


def sample(x):
    m = max(0, x)
    return x, m, m, m


def join(a, b, c):
    c["joins"] += 1
    s, p, q, best = a
    t, u, v, other = b
    return s + t, max(p, s + u), max(v, q + t), max(best, other, q + u)


class Scan:
    """Application-specific single-pass algorithm on raw samples."""
    def __init__(self, data, c):
        self.a = list(data)
        c.update(read=len(data), write=len(data))

    def replace(self, i, x, c):
        self.a[i] = x
        c["write"] += 1

    def query(self, l, r, c):
        if l == r:
            return ZERO
        total = peak = low = best = 0
        for i in range(l, r):
            total += self.a[i]
            peak = max(peak, total)
            low = min(low, total)
            best = max(best, total - low)
        c.update(read=r-l, scalar=5*(r-l)+1)
        return total, peak, total - low, best


class Tree:
    """Flat tree, one visit per maximal aligned piece. Power-of-two length."""
    def __init__(self, data, c):
        n = self.n = len(data)
        a = self.a = list(chain(repeat(None, n), map(sample, data)))
        for i in range(n-1, 0, -1):
            a[i] = join(a[2*i], a[2*i+1], c)
        c.update(scalar=n, read=3*n-2, write=3*n-1)

    def replace(self, i, x, c):
        k = self.n + i
        value = self.a[k] = sample(x)
        c.update(scalar=1, write=1)
        while k > 1:
            other = self.a[k ^ 1]
            value = join(other, value, c) if k & 1 else join(value, other, c)
            k >>= 1
            self.a[k] = value
            c.update(visit=1, read=1, write=1)

    def query(self, l, r, c):
        out = None
        while l < r:
            width = l & -l if l else self.n
            if width > r - l:
                width = 1 << ((r - l).bit_length() - 1)
            value = self.a[(self.n + l) // width]
            out = value if out is None else join(out, value, c)
            l += width
            c.update(visit=1, read=1)
        return ZERO if out is None else out


class Rows:
    """Fixed-length specialization. An edit forgets the touched page."""
    def __init__(self, data, c):
        self.a = list(map(sample, data))
        self.pages = [{} for _ in range(len(data) // BLOCK)]
        c.update(scalar=len(data), read=len(data), write=len(data), meta=len(self.pages))

    def replace(self, i, x, c):
        self.a[i] = sample(x)
        c.update(scalar=1, write=1, visit=1)
        rows = self.pages[i // BLOCK]
        if rows:
            self.invalidate(rows, i, c)

    def invalidate(self, rows, i, c):
        # Count released slots separately from the discarded dictionary keys.
        for p, row in rows.items():
            if p == 0:
                c["drop"] += 1
            elif not isinstance(row, int):
                c["drop"] += len(row[0]) + len(row[1])
        c["meta"] += len(rows)
        rows.clear()

    def arm(self, stack, first, length, step, c):
        old = len(stack)
        if old >= length:
            c["read"] += 1
            return stack[length - 1]
        if old:
            value = stack[-1]
            c["read"] += 1
        else:
            value = self.a[first]
            stack.append(value)
        for k in range(len(stack), length):
            x = self.a[first + step*k]
            value = join(x, value, c) if step < 0 else join(value, x, c)
            stack.append(value)
        c.update(read=length-old, write=length-old)
        return value

    def piece(self, rows, l, r, c):
        n = r - l
        if n > 2:
            c["probe"] += 1
            if n == BLOCK:
                saved = rows.get(0)
                if saved is not None:
                    c["read"] += 1
                    return saved
            else:
                half = 1 << ((l ^ (r - 1)).bit_length() - 1)
                p = (r - 1) & -half
                row = rows.get(p, 0)
                if isinstance(row, int):
                    c.update(decide=1, meta=1)
                    if row < n:
                        rows[p] = row + 2*n - 4
                    else:
                        row = rows[p] = ([], [])
                if not isinstance(row, int):
                    a = self.arm(row[0], p-1, p-l, -1, c)
                    b = self.arm(row[1], p, r-p, 1, c)
                    return join(a, b, c)

        out = self.a[l]
        for k in range(l+1, r):
            out = join(out, self.a[k], c)
        c["read"] += n
        if n == BLOCK:
            rows[0] = out
            c.update(write=1, meta=1)
        return out

    def query(self, l, r, c):
        out = None
        while l < r:
            page = l // BLOCK
            end = min(r, (page + 1) * BLOCK)
            value = self.piece(self.pages[page], l, end, c)
            out = value if out is None else join(out, value, c)
            c["visit"] += 1
            l = end
        return ZERO if out is None else out


class Trim(Rows):
    """Keep products whose intervals do not contain the replaced position."""
    def invalidate(self, rows, i, c):
        c["probe"] += 1
        if rows.pop(0, None) is not None:
            c.update(drop=1, meta=1)
        # Only one split per level can cover i. Width two is always scanned.
        for half in (2, 4, 8, 16, 32):
            p = (i & -(2*half)) + half
            row = rows.get(p)
            c["probe"] += 1
            if row is None:
                continue
            if isinstance(row, int):
                del rows[p]
                c["meta"] += 1
                continue
            stack, keep = (row[0], p-i-1) if i < p else (row[1], i-p)
            if keep < len(stack):
                c["drop"] += len(stack) - keep
                del stack[keep:]
                c["meta"] += 1


def case(seed, family):
    pick = Random(seed).randrange
    values = tuple(pick(-5, 6) for _ in range(N))
    current = list(values)
    events = []

    def edit(i):
        x = current[i] + (1 if current[i] <= 0 else -1)
        current[i] = x
        events.append(("replace", i, x))

    def ask(l, r):
        events.append(("query", l, r))

    for epoch in range(64):
        if family in ("local", "pivot"):
            # Consume the same draws in both traces to match every query.
            b = BLOCK * pick(4)
            point = pick(64) if epoch % 4 == 0 else pick(8)
            edit(b + (point if family == "local" else 32))
            for _ in range(6):
                ask(b + pick(8, 21), b + pick(42, 61))
        elif family == "mixed":
            edit(pick(N))
            for _ in range(4):
                l = pick(N)
                ask(l, pick(l+1, N+1))
        elif family == "aligned":
            edit(pick(N))
            for width in (N, N//2, N//4, N):
                l = width * pick(N//width)
                ask(l, l + width)
        elif family in ("churn", "tiny"):
            p = BLOCK * pick(4) + 32
            edit(p)
            if family == "churn":
                ask(p-3, p+3)
                ask(p-2, p+4)
            else:
                ask(p-2, p+1)
                ask(p-1, p+2)
        else:
            raise ValueError(family)
    return values, events


def arithmetic(c):
    return c["scalar"] + 8*c["joins"]


def navigation(c):
    return c["visit"] + c["probe"] + c["decide"] + c["meta"]


def run(family):
    methods = (Scan, Tree, Rows, Trim)
    totals = {method: [Counter() for _ in range(3)] for method in methods}
    queries = edits = 0
    for seed in SEEDS:
        data, events = case(seed, family)
        queries += sum(kind == "query" for kind, _, _ in events)
        edits += sum(kind == "replace" for kind, _, _ in events)
        answers = []
        for method in methods:
            setup, update, query = totals[method]
            engine = method(data, setup)
            saved = []
            for kind, a, b in events:
                if kind == "replace":
                    engine.replace(a, b, update)
                else:
                    got = engine.query(a, b, query)
                    if method is Scan:
                        answers.append(got)
                    if got != answers[len(saved)]:
                        raise AssertionError((method.__name__, seed, family, a, b, got))
                    saved.append(got)
            del engine
            if saved != answers:
                raise AssertionError("saved answers changed")
    print(family, queries, "queries", edits, "replacements")
    for method in methods:
        phases = totals[method]
        c = sum(phases, Counter())
        print(method.__name__, "arithmetic", *(arithmetic(p) for p in phases),
              "total", arithmetic(c), "joins", c["joins"],
              "reads/writes/drops", c["read"], c["write"], c["drop"],
              "navigation", navigation(c), "parts", c["visit"], c["probe"],
              c["decide"], c["meta"])


def check():
    def exhaustive(values):
        n = len(values)
        return (sum(values), max(sum(values[:k]) for k in range(n+1)),
                max(sum(values[k:]) for k in range(n+1)),
                max(sum(values[i:j]) for i in range(n+1) for j in range(i, n+1)))

    assert exhaustive([5, -9, 4])[-1] == 5
    assert exhaustive([4, 5, -9])[-1] == 9
    data = [5, -9, 4, 4, -2, -2, 0, 1] * 16
    c = Counter()
    machines = [m(data, c) for m in (Scan, Tree, Rows, Trim)]
    saved = []
    for i in (0, 31, 32, 63, 64, 65, 95, 96, 127):
        data[i] += 3
        for engine in machines:
            engine.replace(i, data[i], c)
        for p in (32, 64, 96):
            for l, r in ((p, p), (p-5, p+6), (p-4, p+5), (p-6, p+7), (p, p+1)):
                expected = exhaustive(data[l:r])
                for engine in machines:
                    got = engine.query(l, r, c)
                    assert got == expected
                    saved.append((got, expected))
        for l, r in ((0, 128), (0, 64), (1, 127), (32, 94), (64, 128)):
            answers = [machine.query(l, r, c) for machine in machines]
            assert all(x == answers[0] for x in answers)
    del engine, machines
    assert all(x == y for x, y in saved)
    print("Order, duplicates, empty ranges, boundary repairs and saved replies passed.")


if __name__ == "__main__":
    check()
    for scenario in ("local", "pivot", "mixed", "aligned", "churn", "tiny"):
        run(scenario)
