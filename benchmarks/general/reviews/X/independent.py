"""Threshold dashboard: two-slot policies versus scans and a prefix index."""

from collections import Counter
from itertools import permutations

DOMAIN, GROUPS, EVENTS = 512, 4, 256


def records(family):
    for i in range(EVENTS):
        rank = (73 * i + 19) % EVENTS
        delay = 2 * rank + 1 if family == 1 else 64 * (rank // 32) + family % 32
        group = 0 if (rank + family) % 7 < 3 else 1 + (i // 9 + family) % 3
        yield delay, group


def reference(rows, x):
    # Independent, group-major oracle, excluded from all policy counts.
    return tuple(sum(g == k and t <= x for t, g in rows) for k in range(GROUPS))


def scan(rows, x, c, certify=False):
    counts = [0] * GROUPS
    low, stop = 0, DOMAIN
    c["calls"] += 1
    c["events"] += len(rows)
    c["zero"] += GROUPS
    if certify:
        c["bounds"] += len(rows)
        for t, g in rows:
            if t <= x:
                counts[g] += 1
                c["adds"] += 1
                if t > low:
                    low = t
                    c["tighten"] += 1
            elif t < stop:
                stop = t
                c["tighten"] += 1
    else:
        for t, g in rows:
            if t <= x:
                counts[g] += 1
                c["adds"] += 1
    c["copied"] += GROUPS
    return tuple(counts), low, stop


class Slots:
    """Independent implementation of the reviewed policy and its variant."""

    def __init__(self, data, c, certify=False, wait=28):
        self.data, self.c, self.certify = data, c, certify
        self.bands = [None, None]  # family, low, exclusive stop, tag, reply
        self.wait = wait
        self.pause = self.streak = 0

    def apply(self, family, x):
        c = self.c
        c["gates"] += 1
        for i, entry in enumerate(self.bands):
            if i:
                if self.pause:
                    self.pause -= 1
                    c["bypass"] += 1
                    return scan(self.data[family], x, c)[0]
                c["probes"] += 1
            if entry is None:
                continue
            c["slots"] += 1
            f, low, stop, _, reply = entry
            if family != f:
                continue
            c["intervals"] += 1
            if low <= x < stop:
                if i:
                    self.bands[0], self.bands[1] = entry, self.bands[0]
                    c["swaps"] += 1
                self.streak = self.pause = 0
                c["hits"] += 1
                return reply

        answer, lo, hi = scan(self.data[family], x, c, self.certify)
        if self.certify:
            self.bands[1] = (family, lo, hi, None, answer)
            c["install"] += 1
        else:
            tag = sum(answer)
            c["tags"] += 1
            c["folds"] += len(answer)
            for i, entry in enumerate(self.bands):
                c["matches"] += 1
                if entry and entry[0] == family and entry[3] == tag:
                    _, lo, hi, _, previous = entry
                    self.bands[i] = (family, min(lo, x), max(hi, x + 1), tag, previous)
                    c["widen"] += 1
                    break
            else:
                self.bands[1] = (family, x, x + 1, tag, answer)
                c["install"] += 1
        self.streak += 1
        if self.streak == 4:
            self.streak, self.pause = 0, self.wait
        return answer


class Prefix:
    """Build an immutable reply for each tick, lazily per requested family."""

    def __init__(self, data, c):
        self.data, self.c, self.tables = data, c, {}

    def apply(self, family, x):
        c = self.c
        c["lookups"] += 1
        table = self.tables.get(family)
        if table is None:
            rows = self.data[family]
            table = [[0] * GROUPS for _ in range(DOMAIN)]
            c["builds"] += 1
            c["events"] += len(rows)
            c["zero"] += DOMAIN * GROUPS
            for t, g in rows:
                table[t][g] += 1
            c["adds"] += len(rows)
            for t, row in enumerate(table):
                if t:
                    for g in range(GROUPS):
                        row[g] += table[t - 1][g]
                table[t] = tuple(row)
            c["adds"] += (DOMAIN - 1) * GROUPS
            c["copied"] += DOMAIN * GROUPS
            self.tables[family] = table
        return table[x]


def streams():
    levels = list(range(192, 256))
    for name, order in (
        ("ends", [192, 255] + levels[1:-1]),
        ("up", levels),
        ("shuffle", [192 + (17 * i + 13) % 64 for i in range(64)]),
        ("sweep", range(0, DOMAIN, 4)),
    ):
        yield name, [(0, x) for x in order]
    yield "changing", [(1, x) for x in range(1, 257, 2)]
    yield "rotate", [(f, 200 + i % 32) for i in range(32) for f in (0, 2, 3)]
    yield "oneoff", [(f, 200 + f) for f in range(16)]


def evaluate(data, requests, method, expected):
    c = Counter()
    if method == "prefix":
        apply = Prefix(data, c).apply
    elif method == "scan":
        def apply(family, x):
            return scan(data[family], x, c)[0]
    else:
        apply = Slots(data, c, method == "certificate").apply
    saved = []
    for i, (f, x) in enumerate(requests):
        reply = apply(f, x)
        if reply != expected[i]:
            raise AssertionError((method, f, x))
        saved.append(reply)
    del apply
    if saved != expected:
        raise AssertionError("retained replies changed")
    return c


def verify():
    # Exhaust all thresholds and both boundaries, including duplicate delays.
    for f in (0, 1, 3):
        rows = tuple(records(f))
        oracle = [reference(rows, x) for x in range(DOMAIN)]
        for x, expected in enumerate(oracle):
            reply, lo, hi = scan(rows, x, Counter(), True)
            assert lo <= x < hi and reply == expected
            assert all(value == reply for value in oracle[lo:hi])
            assert lo == 0 or oracle[lo - 1] != reply
            assert hi == DOMAIN or oracle[hi] != reply

    # Permute seven distinct ticks inside one plateau. Counts depend only
    # on order. Two events suffice to exercise the same tag behavior.
    data = {0: ((192, 3), (256, 1))}
    for wait in (0, 28):
        distribution = Counter()
        for order in permutations(range(192, 199)):
            c = Counter()
            cache = Slots(data, c, wait=wait)
            replies = [cache.apply(0, x) for x in order]
            assert replies == [(0, 0, 0, 1)] * len(order)
            distribution[c["calls"]] += 1
        print("pause", wait, "solves and frequencies", sorted(distribution.items()))


def main():
    verify()
    fields = ("calls events zero adds copied builds lookups gates probes slots "
              "intervals bypass hits tags folds matches install widen swaps "
              "bounds tighten").split()
    print("case n method", *fields)
    for name, requests in streams():
        data = {f: tuple(records(f)) for f in sorted({f for f, _ in requests})}
        expected = [reference(data[f], x) for f, x in requests]
        for method in ("scan", "brackets", "certificate", "prefix"):
            c = evaluate(data, requests, method, expected)
            print(name, len(requests), method, *(c[k] for k in fields))


if __name__ == "__main__":
    main()
