"""Weak-cache controls and a transfer test for timetable occupancy blocks."""

from collections import Counter, OrderedDict
from weakref import ref


def openings(view):
    """Earliest longest open run and total open minutes. Zero means available."""
    start = best = run = total = 0
    for i, flag in enumerate(view):
        if flag:
            run = 0
        else:
            run += 1
            total += 1
            if run > best:
                best, start = run, i + 1 - run
    return start, best, total


class Routed:
    """Same direct mapping, immediate replacement."""

    def __init__(self, fn, slots=8):
        self.fn = fn
        self.table = [None] * slots
        self.work = Counter()

    def __call__(self, hint, view):
        if len(view) < 64:
            return self.fn(view)
        i = hint % len(self.table)
        item = self.table[i]
        self.work["routes"] += 1
        if item is not None:
            self.work["checks"] += 1
            if item[0]() is view:
                return item[1]
        value = self.fn(view)
        self.table[i] = ref(view), value
        self.work["refs"] += 1
        self.work["writes"] += 1
        return value


class Associative:
    """Verified weak identity LRU, optionally bypass once per credited victim."""

    def __init__(self, fn, credit=False, slots=8):
        self.fn = fn
        self.credit = credit
        self.slots = slots
        self.table = OrderedDict()
        self.work = Counter()

    def __call__(self, hint, view):
        if len(view) < 64:
            return self.fn(view)
        token = id(view)
        book, work = self.table, self.work
        item = book.get(token)
        work["routes"] += 1
        if item is not None:
            work["checks"] += 1
            if item[0]() is view:
                if self.credit:
                    item[2] = True
                book.move_to_end(token)
                work["moves"] += 1
                return item[1]
            del book[token]  # expired address, no valid answer
            work["pops"] += 1

        value = self.fn(view)
        if len(book) == self.slots:
            old, victim = book.popitem(last=False)
            work["pops"] += 1
            if self.credit and victim[2]:
                work["checks"] += 1
                if victim[0]() is not None:
                    victim[2] = False
                    book[old] = victim
                    work["bypass"] += 1
                    return value
        book[token] = [ref(view), value, False]
        work["refs"] += 1
        work["writes"] += 1
        return value


def blocks(n):
    # One immutable owner and one pre-existing view per resource.
    def schedule(i):
        busy = 1 + i % 48
        gap = 1 + (7 * i) % 90
        return bytes([1]) * busy + bytes(gap) + bytes([1]) * (240 - busy - gap)

    owner = memoryview(b"".join(schedule(i) for i in range(n)))
    return tuple(owner[i:i + 240] for i in range(0, len(owner), 240))


def workloads():
    for name, n in (("stable", 8), ("rank", 8), ("refresh", 128),
                    ("short-stable", 104), ("short-rank", 104),
                    ("long-stable", 392), ("long-rank", 392)):
        data = blocks(n)

        def hot(r):
            # Resource order and answers are identical for both hint policies.
            order = ((i + r) % 8 for i in range(8))
            return tuple((i if name.endswith("rank") else k, data[k])
                         for i, k in enumerate(order))

        if name in ("stable", "rank"):
            batches = [hot(r) for r in range(32)]
        elif name == "refresh":
            batches = [tuple(enumerate(data[j:j + 8]))
                       for j in range(0, n, 8) for _ in range(2)]
        else:
            gap = 6 if name.startswith("short") else 24
            batches = [hot(0), hot(0)]
            for r in range(16):
                j = 8 + r * gap
                batches.append(tuple((i, data[i]) for i in range(j, j + gap)))
                batches.append(hot(r + 1))
        yield name, n, ((), *batches, ())


def run(factory, batches, expected, target=False):
    calls = 0

    def counted(view):
        nonlocal calls
        calls += 1
        return openings(view)

    memo = factory(counted)
    events = Counter()
    saved = []
    for i, batch in enumerate(batches):
        answers = []
        for hint, view in batch:
            answers.append(memo(hint, view))
            if target:
                events[memo.event] += 1
        saved.append(tuple(answers))
        assert saved[-1] == expected[i]
    if target:
        contested = events["stage"] + events["replace"] + events["veto"]
        routes = sum(events.values()) - events["tiny"]
        misses = routes - events["hit"]
        maintained = events["fill"] + contested
        assert maintained == misses - events["skip"]
        if memo.window:
            assert 4 * maintained <= misses + 3 * memo.window * (events["hit"] + 1)
        work = Counter(routes=routes, checks=routes + contested,
                       refs=events["fill"] + events["stage"],
                       writes=events["fill"] + events["replace"],
                       skipped=events["skip"])
        assert calls == sum(events.values()) - events["hit"]
    else:
        work = memo.work
    del memo
    assert tuple(saved) == expected
    assert work["bypass"] <= sum(map(len, batches)) - calls
    return (calls, *(work[k] for k in
                     ("routes", "checks", "refs", "writes", "moves", "pops",
                      "bypass", "skipped")))


def checks(factories):
    # No result or weak cache may keep a wrapper alive after its caller leaves.
    for name, factory in factories:
        memo = factory(openings)
        view = blocks(1)[0]
        token = ref(view)
        saved = memo(0, view)
        assert memo(-8, view) == saved
        del view
        assert token() is None
        for page in blocks(40):
            assert memo(0, page) == openings(page)
        del memo
        assert saved == (1, 1, 1)

    # Vary cohort lifetime with distinct live tokens and no within-pass conflicts.
    for p in (1, 2, 3, 4, 5, 8):
        data = blocks(80)
        batches = tuple(tuple(enumerate(data[j:j + 8]))
                        for j in range(0, 80, 8) for _ in range(p))
        expected = tuple(tuple(openings(v) for _, v in b) for b in batches)
        counts = dict((name, run(f, batches, expected, name.startswith("target"))[0])
                      for name, f in factories)
        assert counts["LRU"] == counts["routed"] == 80
        print("passes", p, "out of", 80 * p, counts)


def main(target=None):
    factories = [("routed", Routed), ("LRU", Associative),
                 ("credit", lambda fn: Associative(fn, credit=True))]
    if target is not None:
        factories.extend([("target", target),
                          ("target-always", lambda fn: target(fn, window=0))])
    print("case views requests policy calls routes checks refs writes moves pops bypass skipped")
    for name, n, batches in workloads():
        expected = tuple(tuple(openings(v) for _, v in b) for b in batches)
        if name.endswith("stable"):
            previous = expected
        if name.endswith("rank"):
            assert previous == expected
        size = sum(map(len, batches))
        for policy, factory in factories:
            row = run(factory, batches, expected, policy.startswith("target"))
            print(name, n, size, policy, *row)
    checks(factories)


if __name__ == "__main__":
    main()
