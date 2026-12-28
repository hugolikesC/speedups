"""Online reuse between two measured endpoints. Run with python3 -B."""

from collections import Counter
from typing import NamedTuple


class Band(NamedTuple):
    family: int
    low: int
    high: int
    tag: int | None
    answer: tuple


class Brackets:
    """One protected observation and one trial, with bounded probe bursts.

    Within one immutable family, equal non-None tags at ordered endpoints
    must prove identical full answers on the entire closed interval.
    """

    def __init__(self, solve, tag, counts, pause=28):
        self.solve, self.tag, self.c = solve, tag, counts
        self.slots = [None, None]
        self.pause = pause
        self.wait = self.misses = 0

    def _covers(self, b, family, x):
        if b is None:
            return False
        self.c["slots"] += 1
        if b.family != family:
            return False
        self.c["intervals"] += 1
        return b.low <= x <= b.high

    def _learn(self, family, x, result):
        c = self.c
        c["tags"] += 1
        tag = self.tag(result, c)
        if tag is not None:
            for i, b in enumerate(self.slots):
                c["matches"] += 1
                if b is not None and b.family == family and b.tag == tag:
                    self.slots[i] = Band(family, min(b.low, x), max(b.high, x),
                                         tag, b.answer)
                    c["widen"] += 1
                    return
        self.slots[1] = Band(family, x, x, tag, result)
        c["install"] += 1

    def apply(self, family, x):
        c = self.c
        c["gates"] += 1
        # Keep testing the last successful band even during a pause.
        if self._covers(self.slots[0], family, x):
            c["hits"] += 1
            self.misses = self.wait = 0
            return self.slots[0].answer
        if self.wait:
            self.wait -= 1
            c["bypass"] += 1
            return self.solve(family, x, c)

        c["probes"] += 1
        if self._covers(self.slots[1], family, x):
            c["hits"] += 1
            c["swaps"] += 1
            self.slots.reverse()
            self.misses = 0
            return self.slots[0].answer

        result = self.solve(family, x, c)
        self._learn(family, x, result)
        self.misses += 1
        if self.misses == 4:
            self.wait = self.pause
            self.misses = 0
        return result


def direct(solve, requests, c):
    return tuple(solve(f, x, c) for f, x in requests)


def memo(solve, requests, c):
    """Comparison allowing one retained answer per distinct request."""
    table = {}
    results = []
    for key in requests:
        c["lookups"] += 1
        value = table.get(key)
        if value is None:
            value = table[key] = solve(*key, c)
            c["install"] += 1
        else:
            c["hits"] += 1
        results.append(value)
    return tuple(results)


def exact_only(answer, c):
    return None


# Each solver reads one immutable family. Counters describe the work of
# producing results, independently of checks and the outer stream tuple.
def reachable(graph, limit, c):
    seen = [False] * len(graph)
    seen[0] = True
    todo = [0]
    visits = len(graph)  # final ordered vertex scan
    while todo:
        u = todo.pop()
        visits += 1 + len(graph[u])
        for v, cost in graph[u]:
            if cost <= limit and not seen[v]:
                seen[v] = True
                todo.append(v)
    c["visits"] += visits
    return tuple(i for i, yes in enumerate(seen) if yes)


def vertex_count(answer, c):
    return len(answer)


def wrap(widths, limit, c):
    ends = []
    used = 0
    for i, width in enumerate(widths):
        if used and used + width > limit:
            ends.append(i)
            used = 0
        used += width
    c["visits"] += len(widths)
    ends.append(len(widths))
    return tuple(ends)


def slack(ends, c):
    if len(ends) > 16:
        return None
    c["folds"] += len(ends)
    n = ends[-1]
    return sum(n - end for end in ends)


def pack(items, budget, c):
    # Prefer greater utility, then less weight, then greater selection mask.
    best = [(0, 0, 0)] * (budget + 1)
    visits = len(best) + len(items)  # table initialization and mask decoding
    for i, (weight, utility) in enumerate(items):
        visits += max(0, budget + 1 - weight)
        for b in range(budget, weight - 1, -1):
            gain, neg_weight, mask = best[b - weight]
            candidate = (gain + utility, neg_weight - weight, mask | (1 << i))
            if candidate > best[b]:
                best[b] = candidate
    c["visits"] += visits
    gain, _, mask = best[budget]
    return (gain,) + tuple(i for i in range(len(items)) if mask & (1 << i))


def utility(answer, c):
    return answer[0]


def graph_data(f):
    # A directed corridor, with shortcuts inside the first connected region.
    n = 64
    split = 32 + f % 16
    rows = []
    for i in range(n):
        row = []
        if i + 1 < n:
            cost = 25 + (i * 13 + f) % 40 if i + 1 < split else 96 + i - split + 1
            row.append((i + 1, cost))
        row.append(((i * 7 + f + 3) % split, 64 + (i * 11 + f) % 32))
        rows.append(tuple(row))
    return tuple(rows)


def word_data(f):
    return tuple(48 + (i * i + 7 * i + f // (1 + i % 17)) % 4
                 for i in range(61 + f % 4))


def item_data(f):
    items = tuple((32 * (1 + (i + f) % 4), 10 + (7 * i + 3 * f) % 17)
                  for i in range(11))
    return items + ((101 + f % 20, 1),)


def bind(fn, data):
    def solve(f, x, c):
        c["calls"] += 1
        answer = fn(data[f], x, c)
        c["emitted"] += len(answer)
        return answer
    return solve


def streams(lo):
    # The first two requests span a band. Every level in it occurs once.
    band = [(0, lo + i) for i in (0, 31, *range(1, 31))]
    unrelated = [(i, lo - 30 + (37 * i) % 75) for i in range(1, 65)]
    revival = [(65, lo + offset) for offset in (4, 27, 15)] * 16
    scatter = [(0, lo - 30 + (41 * i + 19) % 97) for i in range(97)]
    return {
        "distinct": band,
        "scatter": scatter,
        "local": sorted(scatter, key=lambda q: (q[1] - lo + 30) // 12),
        "switch": band + unrelated[:43] + band[::-1] + unrelated[:35] + revival + band,
        "unrelated": unrelated,
        "drift": [(0, x) for x in range(lo - 40, lo + 56)],
        # Four failures start a pause just before repeated work.
        "blind": (unrelated[:4] + [(65, lo)] * 28) * 3,
    }


def compare(solve, tag, requests):
    reference = Counter()
    expected = direct(solve, requests, reference)
    memo_counts = Counter()
    repeated = memo(solve, requests, memo_counts)
    assert repeated == expected
    rows = {"direct": reference, "memo": memo_counts}
    for label, summary, pause in (("exact", exact_only, 0), ("always", tag, 0),
                                  ("gated", tag, 28)):
        c = Counter()
        runner = Brackets(solve, summary, c, pause)
        actual = tuple(runner.apply(f, x) for f, x in requests)
        assert actual == expected
        assert c["gates"] == len(requests) == c["calls"] + c["hits"]
        assert c["probes"] == c["tags"] + c["swaps"]
        assert c["tags"] + c["bypass"] == c["calls"]
        assert c["tags"] == c["install"] + c["widen"]
        assert c["folds"] <= 16 * c["tags"]
        rows[label] = c
    return rows


def main():
    fields = ("calls visits emitted lookups gates bypass probes slots intervals hits "
              "tags folds matches install widen swaps").split()
    print("application stream n policy", *fields)
    for name, make_data, fn, tag, low in (
        ("graph", graph_data, reachable, vertex_count, 64),
        ("wrap", word_data, wrap, slack, 204),
        ("pack", item_data, pack, utility, 96),
    ):
        data = tuple(make_data(f) for f in range(66))
        solve = bind(fn, data)
        for stream, requests in streams(low).items():
            for label, c in compare(solve, tag, requests).items():
                print(name, stream, len(requests), label, *(c[key] for key in fields))


if __name__ == "__main__":
    main()
