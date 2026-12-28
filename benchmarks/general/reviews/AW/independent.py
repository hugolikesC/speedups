"""An ordered selection experiment for rows of binary component costs."""

from collections import Counter
from itertools import islice, product
from random import Random


class Group:
    def __init__(self, cap, stats):
        self.cap, self.stats = cap, stats
        self.need, self.ids, self.next = 0, [], None

    def __lt__(self, other):
        self.stats["sort"] += 1
        return self.cap < other.cap


def prefix(ids, k):
    return tuple(islice(ids, min(k, len(ids))))


class Sweep:
    """Batch equal caps, sweep loosest first and memoize forced exact costs."""

    def __init__(self, rows):
        self.rows = rows
        self.sums = [None] * len(rows)
        self.c = Counter(init=len(rows))

    def apply(self, batch):
        groups, tickets, c = {}, [], self.c
        for cap, k in batch:
            if not k:
                tickets.append(None)
                continue
            c["lookup"] += 1
            if (g := groups.get(cap)) is None:
                g = groups[cap] = Group(cap, c)
                c["groups"] += 1
            g.need = max(g.need, k)
            tickets.append(g)
        head = None
        for g in sorted(groups.values()):
            g.next, head = head, g
        for i, row in enumerate(self.rows):
            if head is None:
                break
            c["probes"] += 1
            if self.sums[i] is None:
                self.sums[i] = row.count(1)
                c["flags"] += len(row)
                c["full"] += 1
                c["writes"] += 1
            prev, g = None, head
            while g is not None:
                c["tests"] += 1
                if self.sums[i] > g.cap:
                    break
                g.ids.append(i)
                c["append"] += 1
                if len(g.ids) == g.need:
                    c["unlink"] += 1
                    if prev is None:
                        head = g.next
                    else:
                        prev.next = g.next
                else:
                    prev = g
                g = g.next
        return tuple(prefix(g.ids, k) if g else ()
                     for g, (_, k) in zip(tickets, batch))


class Prefixes:
    """An eager exact index, a progressive cursor, or progressive masks."""

    def __init__(self, rows, method):
        self.rows, self.method = rows, method
        n, self.m = len(rows), len(rows[0])
        m = self.m
        self.c = c = Counter(init=2*m)
        self.ids = [[] for _ in range(m)]
        if method == "index":
            # Counting buckets avoid both sorting and per-query binary search.
            self.todo = [0] * m
            for i, row in enumerate(rows):
                value = row.count(1)
                c["flags"] += m
                c["full"] += 1
                c["tests"] += 1
                if value < m:
                    self.todo[value] |= 1 << i
                    c["writes"] += 1
            for cap in range(1, m):
                self.todo[cap] |= self.todo[cap-1]
                c["writes"] += 1
        else:
            self.state = [(0, m)] * n
            c["init"] += n
            self.todo = [0 if method == "cursor" else (1 << n) - 1] * m

    def eligible(self, i, cap, bit):
        c = self.c
        lo, hi = self.state[i]
        c["tests"] += 1
        if lo > cap:
            return False
        c["tests"] += 1
        if hi <= cap:
            return True
        pos = self.m - (hi - lo)
        row = self.rows[i]
        while True:
            c["flags"] += 1
            c["tests"] += 1
            if row[pos]:
                # A failure invalidates exactly the old lower endpoint.
                if bit:
                    self.todo[lo] ^= bit
                    c["writes"] += 1
                lo += 1
                if lo > cap:
                    passed = False
                    break
            else:
                hi -= 1
                if hi <= cap:
                    passed = True
                    break
            pos += 1
        self.state[i] = lo, hi
        c["writes"] += 1
        c["full"] += lo == hi
        return passed

    def apply(self, batch):
        out, c = [], self.c
        for cap, k in batch:
            ids = self.ids[cap]
            c["lookup"] += 1
            while len(ids) < k:
                left = self.todo[cap]
                if self.method == "cursor":
                    if left == len(self.rows):
                        break
                    i, bit = left, 0
                    self.todo[cap] = left + 1
                    c["writes"] += 1
                else:
                    if not left:
                        break
                    bit = left & -left
                    i = bit.bit_length() - 1
                    c["extract"] += 1
                c["probes"] += 1
                if self.method == "index" or self.eligible(i, cap, bit):
                    if bit:
                        self.todo[cap] ^= bit
                        c["writes"] += 1
                    ids.append(i)
                    c["append"] += 1
            out.append(prefix(ids, k))
        return tuple(out)


def sample(seed, kind):
    draw = Random(seed).random
    rows = []
    for _ in range(64):
        if kind == "edge":
            bits = [1] * 31 + [0] * 32
            for j in range(62, 0, -1):
                p = int(draw() * (j + 1))
                bits[j], bits[p] = bits[p], bits[j]
            bits.append(int(draw() < 0.5))
        else:
            rate = (0.01, 0.04, 0.12, 0.25, 0.50)[int(5 * draw())]
            if kind == "storm":
                rate = 0.30 + 0.50 * draw()
            bits = [int(draw() < rate) for _ in range(64)]
        rows.append(tuple(bits))
    batches = []
    for _ in range(5):
        width = 64 if kind == "edge" else 8
        q = [(int(width * draw()), int(17 * draw())) for _ in range(32)]
        if kind == "edge":
            q[0] = (31, 64)
        batches.append(tuple(q))
    return tuple(rows), tuple(batches)


def reference(rows, batches):
    # Independent output oracle and minimum sufficient prefix for each row.
    sums = tuple(map(sum, rows))
    need = [0] * len(rows)
    saved = []
    for batch in batches:
        answers = []
        for cap, k in batch:
            answer = tuple(i for i, s in enumerate(sums) if s <= cap)[:k]
            answers.append(answer)
            end = 0 if k == 0 else answer[-1] + 1 if len(answer) == k else len(rows)
            for i in range(end):
                reject = sums[i] > cap
                target = cap + 1 if reject else len(rows[i]) - cap
                for j, value in enumerate(rows[i], 1):
                    target -= value == reject
                    if target == 0:
                        need[i] = max(need[i], j)
                        break
        saved.append(tuple(answers))
    return tuple(saved), sum(need)


def run(rows, batches, label=None):
    expected, minimum = reference(rows, batches)
    if label:
        print(label, "IDs", sum(len(x) for b in expected for x in b), "minimum", minimum)
        keys = "init flags full probes tests writes extract append lookup groups sort unlink kept"
        print("method", keys)
    for method in ("sweep", "index", "cursor", "mask"):
        obj = Sweep(rows) if method == "sweep" else Prefixes(rows, method)
        saved = []
        for batch, answer in zip(batches, expected):
            result = obj.apply(batch)
            assert type(result) is tuple and all(type(x) is tuple for x in result)
            assert result == answer, (label, method, rows, batch)
            saved.append(result)
        c = obj.c
        c["kept"] = 0 if method == "sweep" else sum(map(len, obj.ids))
        del obj
        assert tuple(saved) == expected, (label, method, rows, batches)
        if method in ("mask", "cursor"):
            assert c["flags"] == minimum
        if label:
            print(method, *(c[key] for key in keys.split()))


def main():
    count = 0
    for bits in product((0, 1), repeat=6):
        for a, b in product(range(3), repeat=2):
            q = ((a, 1), (b, 2), (a, 0), (b, 1))
            run((bits[:3], bits[3:]), ((), q, q[::-1], ((a, 3),)))
            count += 1
    print(count, "tiny streams passed")
    for kind in ("mixed", "storm", "edge"):
        for seed in (29, 73):
            run(*sample(seed, kind), (kind, seed))


if __name__ == "__main__":
    main()
