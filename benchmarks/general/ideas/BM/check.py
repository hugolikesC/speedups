"""Independent adversarial checks for order, invalidation and AVL structure."""

from collections import Counter
from random import Random

from experiment import Editable, PAGE, direct


def shape(t):
    if not t:
        return ()
    if t.rows is not None:
        assert 1 <= t.size == len(t.rows) <= PAGE and t.height == 1
        return t.rows
    a, b = t.left, t.right
    assert t.size == a.size + b.size and t.height == max(a.height, b.height) + 1
    assert abs(a.height - b.height) <= 1
    return shape(a) + shape(b)


def command(s, row):
    op, x = row
    if op == "set":
        s.put(1, x)
    elif op == "add":
        s.put(1, s.read(1) + x)
    elif op == "mul":
        s.put(1, s.read(1) * x)
    elif op == "emit":
        return s.read(1)
    elif op == "gate" and s.ge(0, x) and not s.ge(0, x + 5):
        s.put(1, x - s.read(1))
        return x


def targeted():
    # A write equal to the original input is still a write. The other child
    # reads that constant, so its read cannot constrain the original input.
    write = (("set", 7),) * PAGE
    emit = (("emit", 0),) * PAGE
    tree = Editable(command, write + emit, Counter(), adaptive=False)
    old = tree.query((0, 7), Counter())
    c = Counter()
    assert tree.query((0, 9), c) == old and c["calls"] == 0 and c["hits"] == 1
    assert old == ((0, 7), tuple((i, 7) for i in range(PAGE, 2 * PAGE)))
    # A changed prefix produces the same downstream state after the reset.
    tree.splice(0, 0, (("gate", 3),), Counter())
    for level in (3, 7, 8, 3, 2):
        c = Counter()
        ans = tree.query((level, 11), c)
        prefix = ((0, 3),) if 3 <= level < 8 else ()
        assert ans == ((level, 7), prefix + tuple((p + 1, v) for p, v in old[1]))
        assert c["calls"] == (0 if level == 7 else 1)
    rev = Editable(command, emit + write, Counter(), adaptive=False)
    rev.query((0, 7), Counter())
    assert rev.query((0, 9), Counter())[1][0] == (0, 9)
    # Same multiset and duplicate operations, different order.
    a, m = ("add", 2), ("mul", 3)
    tree.splice(0, 1 + len(write), (a, a, m), Counter())
    assert tree.query((0, 1), Counter())[1][0] == (3, 15)
    tree.splice(1, 2, (m, a), Counter())
    assert tree.query((0, 1), Counter())[1][0] == (3, 11)
    tree.splice(0, PAGE + 3, (), Counter())
    assert tree.query((1, 2), Counter()) == ((1, 2), ())
    assert old[1][0] == (PAGE, 7)


def stress(seed, adaptive):
    r = Random(seed)
    pool = (("mul", 2), ("set", 0), ("add", 3), ("gate", 1),
            ("emit", 0), ("gate", -2), ("add", -7), ("set", 4))
    rows = ()
    tree = Editable(command, rows, Counter(), adaptive=adaptive)
    c = Counter()
    saved = []
    for j in range(300):
        if j % 3 != 2:
            p = r.choice((0, len(rows), r.randrange(len(rows) + 1)))
            drop = min(len(rows) - p, r.randrange(45))
            size = r.choice((0, 1, 2, 31, 32, 33, 65))
            insert = tuple(r.choice(pool) for _ in range(size))
            if len(rows) > 512:
                p, drop, insert = 0, len(rows) - 32, ()
            tree.splice(p, drop, insert, c)
            rows = rows[:p] + insert + rows[p + drop:]
            assert shape(tree.root) == rows
        init = (r.randrange(-4, 10), r.randrange(-5, 5))
        answer = tree.query(init, c)
        expected = direct(command, rows, init, Counter())
        assert answer == expected, (seed, adaptive, j)
        if j % 40 == 0:
            saved.append((answer, expected))
    del tree
    assert all(a == b for a, b in saved)


if __name__ == "__main__":
    targeted()
    for seed in (1, 2):
        for adaptive in (False, True):
            stress(seed, adaptive)
    print("targeted and 1200 differential queries passed")
