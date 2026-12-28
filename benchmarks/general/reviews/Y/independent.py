"""Exact level-up streams. Optionally pass a directory with the earlier experiment.py."""

from dataclasses import dataclass
from functools import cmp_to_key
from math import isqrt
from random import Random


@dataclass(frozen=True, slots=True)
class Ladder:
    scale: int

    def rank(self, xp):
        return (isqrt(1 + 8 * (xp // self.scale)) - 1) // 2

    def select(self, level):
        return self.scale * level * (level + 1) // 2


@dataclass(slots=True)
class Work:
    rows: int = 0
    binds: int = 0
    map_ops: int = 0
    peak_live: int = 0
    nodes_created: int = 0
    peak_heap: int = 0
    tests: int = 0
    comparisons: int = 0
    placements: int = 0
    pops: int = 0
    ranks: int = 0
    refreshes: int = 0
    group_ops: int = 0
    expired: int = 0
    peak_groups: int = 0
    member_ops: int = 0
    staged: int = 0
    peak_batch: int = 0
    sort_items: int = 0
    sort_comparisons: int = 0
    events: int = 0
    reads: int = 0


class _Node:
    __slots__ = "rule", "birth", "count", "due", "index", "only", "members"

    def __init__(self, rule, x, key, ticket):
        self.rule, self.birth, self.count = rule, x, 0
        self.due = x + rule.select(1)
        self.only, self.members = (key, ticket), None

    def add(self, key, ticket, c):
        if self.members is None:
            self.members = dict((self.only,))
            self.only = None
            c.member_ops += 1
        self.members[key] = ticket
        c.member_ops += 1

    def remove(self, key, c):
        if self.members is None:
            return True
        del self.members[key]
        c.member_ops += 1
        if len(self.members) == 1:
            self.only = self.members.popitem()
            self.members = None
            c.member_ops += 1
        return False


class _Queue:
    """Indexed min-heap. A changed root is repaired once per due schedule."""

    def __init__(self, c):
        self.a, self.c = [], c

    def less(self, left, right):
        self.c.comparisons += 1
        return left.due < right.due

    def put(self, i, node):
        self.a[i] = node
        node.index = i
        self.c.placements += 1

    def repair(self, i, node):
        a = self.a
        start = i
        while i and self.less(node, a[(i - 1) // 2]):
            parent = (i - 1) // 2
            self.put(i, a[parent])
            i = parent
        if start == i:
            while 2 * i + 1 < len(a):
                child = 2 * i + 1
                if child + 1 < len(a) and self.less(a[child + 1], a[child]):
                    child += 1
                if not self.less(a[child], node):
                    break
                self.put(i, a[child])
                i = child
        if i != start or a[i] is not node:
            self.put(i, node)

    def insert(self, node):
        self.a.append(None)
        self.repair(len(self.a) - 1, node)
        self.c.nodes_created += 1
        self.c.peak_heap = max(self.c.peak_heap, len(self.a))

    def delete(self, node):
        tail = self.a.pop()
        self.c.pops += 1
        if tail is not node:
            self.repair(node.index, tail)


def process(rows, emit, share=False):
    """Use one node per player, or coalesce equal ladders born at equal XP."""
    c = Work()
    queue = _Queue(c)
    live, enrolling = {}, {}
    x = 0

    def compare(a, b):
        c.sort_comparisons += 1
        return a[0] - b[0]

    def detach(key, node):
        if node.remove(key, c):
            queue.delete(node)
            if share and node.birth == x:
                del enrolling[node.rule]
                c.group_ops += 1

    for i, (amount, key, op, arg) in enumerate(rows):
        c.rows += 1
        x += amount
        if share and amount and enrolling:
            c.expired += len(enrolling)
            enrolling.clear()

        pending = []
        while queue.a:
            c.tests += 1
            node = queue.a[0]
            if node.due > x:
                break
            old = node.count
            node.count = node.rule.rank(x - node.birth)
            node.due = node.birth + node.rule.select(node.count + 1)
            c.ranks += 1
            c.refreshes += 1
            owners = node.members.items() if node.members is not None else (node.only,)
            for who, order in owners:
                pending.append((order, who, old, node.count))
            queue.repair(0, node)

        c.staged += len(pending)
        c.peak_batch = max(c.peak_batch, len(pending))
        if len(pending) > 1:
            c.sort_items += len(pending)
            pending.sort(key=cmp_to_key(compare))
        for _, who, old, end in pending:
            for level in range(old + 1, end + 1):
                emit((i, who, "event", level))
            c.events += end - old

        c.map_ops += 1
        if op == "read":
            item = live.get(key)
            if item is not None:
                node = item[1]
                emit((i, key, "read", (x - node.birth, node.count)))
                c.reads += 1
        elif op == "drop":
            item = live.pop(key, None)
            if item is not None:
                detach(key, item[1])
        elif op == "move":
            _, node = live.pop(key)
            if node.members is None:
                node.only = (arg, i)
            else:
                del node.members[key]
                node.members[arg] = i
                c.member_ops += 2
            live[arg] = (i, node)
            c.map_ops += 1
        elif op == "bind":
            c.binds += 1
            item = live.get(key)
            ticket = i
            if item is not None:
                ticket, node = item
                detach(key, node)
            node = None
            if share:
                node = enrolling.get(arg)
                c.group_ops += 1
            if node is None:
                node = _Node(arg, x, key, ticket)
                queue.insert(node)
                if share:
                    enrolling[arg] = node
                    c.group_ops += 1
                    c.peak_groups = max(c.peak_groups, len(enrolling))
            else:
                node.add(key, ticket, c)
            live[key] = (ticket, node)
            c.map_ops += 1
            c.peak_live = max(c.peak_live, len(live))
        else:
            raise ValueError(op)

    final = tuple((k, n.rule, x - n.birth, n.count) for k, (_, n) in live.items())
    return final, c


def reference(rows):
    """No heap, inverse or grouping. Test successive levels in roster order."""
    live, replies = {}, []
    visits = 0
    for i, (amount, key, op, arg) in enumerate(rows):
        visits += len(live)
        for name, (rule, xp, level) in live.items():
            xp += amount
            while rule.scale * (level + 1) * (level + 2) <= 2 * xp:
                level += 1
                replies.append((i, name, "event", level))
            live[name] = (rule, xp, level)
        if op == "bind":
            live[key] = (arg, 0, 0)
        elif op == "move":
            assert arg not in live
            live[arg] = live.pop(key)
        elif op == "drop":
            live.pop(key, None)
        elif op == "read" and key in live:
            replies.append((i, key, "read", live[key][1:]))
    return replies, tuple((k, *v) for k, v in live.items()), visits


def trial(kind, seed):
    rng = Random(seed)
    names = list(range(24))
    offset = rng.randrange(1, 10)
    if kind == "squads":
        scales = [offset + 9, offset + 16, offset + 29] * 8
        amounts = [rng.randrange(8) for _ in range(3072)]
    elif kind == "duel":
        scales = [offset, offset + 1] + [10**10 + j for j in range(22)]
        points = sorted({p * j * (j + 1) // 2 for p in scales[:2]
                         for j in range(1, 201)})
        amounts = [y - x for x, y in zip([0] + points, points)]
    elif kind == "dense":
        scales = [100 + offset + j for j in names]
        amounts = [(124 + offset) * j for j in range(1, 97)]
    else:
        raise ValueError(kind)

    for key, scale in enumerate(scales):
        yield 0, key, "bind", Ladder(scale)
    for i, amount in enumerate(amounts):
        fresh = 10**15 + seed * 10**6 + i
        j = rng.randrange(len(names))
        if i % 31 == 0:
            yield amount, names[j], "move", fresh
            names[j] = fresh
        elif i % 43 == 0:
            yield amount, names[j], "read", None
        else:
            yield amount, fresh, "read", None
        if kind == "squads" and i % 512 == 511:
            for k in range(4):
                yield 0, names[k], "drop", None
                yield 0, names[k], "bind", Ladder(scales[0])


def small(seed):
    rng = Random(seed)
    live = set()
    for _ in range(240):
        key, amount = rng.randrange(10), rng.choice((0, 0, 1, 2, 9))
        op = rng.randrange(5)
        if op <= 1:
            live.add(key)
            yield amount, key, "bind", Ladder(rng.randrange(1, 4))
        elif op == 2:
            live.discard(key)
            yield amount, key, "drop", None
        elif op == 3 and key in live and 9 - key not in live:
            live.remove(key)
            live.add(9 - key)
            yield amount, key, "move", 9 - key
        else:
            yield amount, key, "read", None


def verify(rows, frozen, label=None):
    expected, final, visits = reference(rows)
    if label:
        print(label, "rows", len(rows), "reference visits", visits,
              "replies", len(expected), "final", len(final))
    saved = []
    for method in ("heap", "shared", "jump") if frozen else ("heap", "shared"):
        replies = []
        if method == "jump":
            state, work = frozen(rows, replies.append)
        else:
            state, work = process(rows, replies.append, share=method == "shared")
            assert work.ranks == work.refreshes and work.peak_heap <= work.peak_live
        assert replies == expected and state == final, (label, method, len(rows))
        assert work.events + work.reads == len(replies)
        saved.append((replies, state))
        if label:
            print(method, work)
    return expected, final, saved


def main(frozen=None):
    # Equal next XP at 3, then different futures. Reverse numerical key order.
    tie = [(0, 8, "bind", Ladder(1)), (0, 4, "bind", Ladder(3)),
           (0, 2, "bind", Ladder(1)), (1, 8, "move", 19),
           (2, 4, "read", None), (3, 2, "drop", None),
           (0, 8, "bind", Ladder(1)), (0, 4, "bind", Ladder(1)),
           (0, 4, "move", 0), (17, 8, "read", None)]
    held = verify(tie, frozen)
    for seed in (17, 83):
        rows = list(small(seed))
        for end in range(len(rows) + 1):
            verify(rows[:end], frozen)
        for kind in ("squads", "duel", "dense"):
            expected, final, saved = verify(list(trial(kind, seed)), frozen, (kind, seed))
            verify(tie, frozen)
            assert all(r == expected and f == final for r, f in saved)
    expected, final, saved = held
    assert all(r == expected and f == final for r, f in saved)
    print("passed tie, 482 prefixes, six complete streams and saved replies")


if __name__ == "__main__":
    import sys

    original = None
    if len(sys.argv) == 2:
        sys.path.insert(0, sys.argv[1])
        from experiment import run as original
    main(original)
