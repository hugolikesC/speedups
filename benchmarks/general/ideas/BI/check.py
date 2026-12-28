"""Check ordering, splice boundaries, old replies, callback counts and admission."""

from itertools import product

from experiment import Online, counts, motion, stock, words


def _order():
    calls = 0

    def concat(x, y):
        nonlocal calls
        calls += 1
        return x + y

    model = [i % 7 for i in range(64)]
    seq = Online(tuple((x,) for x in model), concat, ())
    saved = []

    def query(a, b):
        before = calls
        answer = seq.fold(a, b)
        expected = tuple(model[a:b])
        assert answer == expected and calls - before <= max(0, b - a - 1)
        if (a + 2 * b) % 53 == 0:
            saved.append((answer, expected))

    def edit(a, b, values):
        model[a:b] = values
        seq.splice(a, b, tuple((x,) for x in values))
        sizes = [len(p.cells) for p in seq.pages]
        assert sum(sizes) == len(model)
        assert all(0 < s <= 64 and (s >= 32 or len(sizes) == 1) for s in sizes)
        assert sum(p.slots for p in seq.pages) == seq.c["store"] - seq.c["drop_slots"]

    for _ in range(2):
        for a in range(65):
            for b in range(a, 65):
                query(a, b)
    edit(0, 64, ())
    query(0, 0)
    edit(0, 0, (2, 1, 2) * 85)
    edit(64, 64, (4, 4))
    edit(0, 1, (3,) * 66)
    edit(len(model), len(model), (4,))
    for i in range(100):
        a = (127 * i) % (len(model) + 1)
        b = min(len(model), a + i % 17)
        edit(a, b, tuple((i + k) % 5 for k in range(13 * i % 18)))
        query(0, len(model))
        for start in seq.cuts:
            query(max(0, start - 3), min(len(model), start + 5))
        for k in range(10):
            p = (i + 7 * k) % (len(model) + 1)
            query(p, min(p + 117, len(model)))
    assert calls == counts(seq.c)[0]
    del seq
    assert saved and all(x == y for x, y in saved)


def _offline():
    # Every piece straddles split 16 but has different arm lengths.
    choices = ((1, 2), (3, 1), (2, 4), (16, 1), (1, 16), (14, 13))
    for stream in product(choices, repeat=4):
        machine = Online(tuple(range(32)), int.__add__, 0)
        for x, y in stream:
            assert machine.fold(16 - x, 16 + y) == sum(range(16 - x, 16 + y))
        direct = [2 * (x + y) - 1 for x, y in stream]
        best = sum(direct)
        for j in range(len(stream)):
            left, right = zip(*stream[j:])
            build = 3 * (max(left) + max(right)) - 4
            best = min(best, sum(direct[:j]) + build + 3 * (len(stream) - j))
        work = counts(machine.c)[1]
        assert work < 2 * best and 2 * work <= 3 * sum(direct)


def _semantics():
    moves = ((1, 0, 0), (0, 0, 1), (1, 0, 0))
    path = Online(moves, motion, (0, 0, 0))
    assert path.fold(0, 2) == (1, 0, 1) and path.fold(1, 3) == (0, 1, 1)
    changes = (7, -3, -3, 16, -24, 1, 4) * 12
    ledger = Online(tuple((d, max(0, d), min(40, 40 + d)) for d in changes),
                    stock, (0, 0, 40))
    text = "ab  c ddd " * 9
    layout = Online(tuple((b, b, int(b)) for b in (x != " " for x in text)), words, ())
    for i in range(32):
        j = 52 + i
        d, lo, hi = ledger.fold(i, j)
        for start in range(41):
            level = start
            for delta in changes[i:j]:
                level = min(40, max(0, level + delta))
            assert min(hi, max(lo, start + d)) == level
        assert layout.fold(i, j) == (text[i] != " ", text[j - 1] != " ",
                                     len(text[i:j].split()))


if __name__ == "__main__":
    _order()
    _offline()
    _semantics()
    print("Ordering, edits, callback counts, 1296 switch comparisons and applications passed.")
