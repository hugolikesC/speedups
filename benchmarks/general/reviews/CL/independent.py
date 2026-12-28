"""Ordered scan transfer test. Optionally pass the reviewed experiment.py."""

from collections import Counter
from runpy import run_path
from sys import argv


class Recorder:
    """Flat, single-pass certificate builder for the standalone demonstration."""

    def __init__(self, initial, c):
        self.v, self.c = list(initial), c
        self.required, self.written = {}, {}

    def put(self, i, x):
        self.c["ops"] += 1
        self.v[i] = self.written[i] = x

    def read(self, i):
        self.c["ops"] += 1
        if i not in self.written:
            self.required[i] = (self.v[i], self.v[i])
        return self.v[i]

    def ge(self, i, x):
        self.c["ops"] += 1
        ok = self.v[i] >= x
        if i not in self.written:
            low, high = self.required.get(i, (-float("inf"), float("inf")))
            self.required[i] = (max(low, x), high) if ok else (low, min(high, x - 1))
        return ok


class Two:
    """Retain two validated whole-scan outcomes across changes of input state."""

    def __init__(self, step, records, c, tree=None):
        self.recent = []
        self.step = step
        self.base = tree(step, records, c) if tree else None
        if self.base is None:
            self.rows = list(records)
            c["refs"] += len(records)

    def splice(self, pos, remove, insert, c):
        c["invalidated"] += len(self.recent)
        self.recent.clear()
        if self.base is None:
            if remove != len(insert):
                c["shift"] += len(self.rows) - pos - remove
            self.rows[pos:pos + remove] = insert
            c["insert"] += len(insert)
        else:
            self.base.splice(pos, remove, insert, c)

    def query(self, initial, c):
        for (bounds, patch), out in self.recent:
            c["probes"] += 1
            for i, (low, high) in bounds.items():
                c["checks"] += 1
                if not low <= initial[i] <= high:
                    break
            else:
                state = list(initial)
                for i, x in patch.items():
                    state[i] = x
                c["patches"] += len(patch)
                c["shared"] += len(out)
                c["outputs"] += len(out)
                return tuple(state), out

        if self.base is not None:
            before = c["bypass"]
            answer = self.base.query(initial, c)
            # A bypass leaves the old root certificate attached to the tree.
            if c["bypass"] != before or self.base.root is None:
                return answer
            proof = self.base.root.memo
        else:
            state = Recorder(initial, c)
            out = []
            for j, row in enumerate(self.rows):
                value = self.step(state, row)
                if value is not None:
                    out.append((j, value))
            answer = (tuple(state.v), tuple(out))
            proof = (state.required, state.written)
            c["calls"] += len(self.rows)
            c["entries"] += sum(map(len, proof))
            c["outputs"] += len(out)

        if len(self.recent) == 2:
            self.recent.pop()
            c["evicted"] += 1
        self.recent.insert(0, (proof, answer[1]))
        c["stores"] += 1
        return answer


# Each sheet has opening and closing markers and 30 integer ink readings.
OPEN, CLOSE, WIDTH = -1, -2, 32


def preflight(s, x):
    if x == OPEN:
        s.put(1, 0)
    elif x == CLOSE:
        return s.read(1)
    elif not s.ge(0, x):
        s.put(1, s.read(1) + 1)


def linear(rows, initial):
    limit, count = initial
    out = []
    for i, x in enumerate(rows):
        if x == OPEN:
            count = 0
        elif x == CLOSE:
            out.append((i, count))
        else:
            count += x > limit
    return (limit, count), tuple(out)


class Index:
    """Direct exceedance counts for thresholds 0..100, one table per sheet."""

    @staticmethod
    def table(page, c):
        c["builds"] += 1
        counts = [0] * 101
        for i in range(1, WIDTH - 1):
            counts[page[i]] += 1
        total = 0
        for v in range(100, -1, -1):
            counts[v], total = total, counts[v] + total
        return counts

    def __init__(self, rows, c):
        self.pages = []
        for i in range(0, len(rows), WIDTH):
            page = [rows[i + j] for j in range(WIDTH)]
            self.pages.append((page, self.table(page, c)))
        c["refs"] += len(rows)

    def splice(self, pos, remove, insert, c):
        i, j = divmod(pos, WIDTH)
        if j:
            assert j < WIDTH - 1 and remove == len(insert) == 1
            page = self.pages[i][0]
            page[j] = insert[0]
            self.pages[i] = (page, self.table(page, c))
            c["refs"] += 1
        else:
            assert (remove, len(insert)) in ((0, WIDTH), (WIDTH, 0))
            c["shift"] += len(self.pages) - i - remove // WIDTH
            if insert:
                page = list(insert)
                c["refs"] += WIDTH
                self.pages.insert(i, (page, self.table(page, c)))
            else:
                del self.pages[i]

    def query(self, initial, c):
        limit, count = initial
        out = []
        for i, (_, table) in enumerate(self.pages, 1):
            count = table[limit]
            out.append((i * WIDTH - 1, count))
        c["lookups"] += len(out)
        return (limit, count), tuple(out)


def sheet(p, sweep):
    if sweep:
        samples = tuple((7 * j + p) % 30 for j in range(30))
    else:
        # Each sheet has at least one reading in each of three bands.
        samples = tuple((0, 43, 74)[(j * 7 + p + j // 4) % 3] +
                        (j * 11 + 5 * p) % 18 for j in range(30))
    return (OPEN,) + samples + (CLOSE,)


def edit(t, name):
    if not t or name not in ("local", "switch"):
        return None
    p = (3 + 5 * ((t - 1) // 4)) % 32
    if t % 4 == 1:
        return (p * WIDTH, 0, sheet(p, False))
    if t % 4 == 2:
        return ((p + 1) * WIDTH + 7, 1, (93,))
    if t % 4 == 3:
        return (p * WIDTH, WIDTH, ())
    return None


def trial(name, method, tree):
    rows = tuple(x for p in range(32) for x in sheet(p, name == "sweep"))
    if name == "local":
        rows = rows[:5] + (30,) + rows[6:]
    flat = list(rows)
    setup, edits, work = Counter(), Counter(), Counter()
    index_setup, index_edits, probes = Counter(), Counter(), Counter()
    index = Index(rows, index_setup)
    if method == "original":
        engine = tree(preflight, rows, setup)
    else:
        engine = Two(preflight, rows, setup, tree if method == "tree2" else None)
    kept = []
    visits = 0
    for t in range(25):
        change = edit(t, name)
        if change:
            pos, remove, insert = change
            flat[pos:pos + remove] = insert
            index.splice(*change, index_edits)
            engine.splice(*change, edits)
        if name in ("alternate", "switch"):
            limit = (61 if t % 2 else 18) + t // 2
        else:
            limit = t if name == "sweep" else 18 + t
        initial = (limit, 0)
        visits += len(flat)
        expected = linear(flat, initial)
        actual = engine.query(initial, work)
        other = index.query(initial, probes)
        assert actual == other == expected, (name, t)
        kept.append((actual, other, expected))
    del engine, index
    assert all(x == y == z for x, y, z in kept)
    assert work["outputs"] == probes["lookups"] == visits // WIDTH
    if method == "flat2":
        print(name, "index", dict(index_setup), dict(index_edits), dict(probes))
    print(name, method, "direct records", visits, "setup", dict(setup),
          "edits", dict(edits), "queries", dict(work))


def edge_checks(tree):
    def gate(s, threshold):
        s.put(1, 7)
        if s.ge(0, threshold):
            return s.read(1)

    # Cold A, cold B, bypass C, then B again. Never save C under B's guard.
    rows = (0, 1, 2)
    c = Counter()
    obj = Two(gate, rows, c, tree)
    saved = []
    for i, level in enumerate((-1, 0, 1, 0, -2, 2, 1)):
        initial = (level, 7 if i == 0 else 91, i)
        out = tuple((j, 7) for j, x in enumerate(rows) if level >= x)
        expected = ((level, 7, i), out)
        actual = obj.query(initial, c)
        assert actual == expected
        saved.append((actual, expected))
    if tree:
        assert c["bypass"] > 0
    obj.splice(0, 3, (), c)
    assert obj.query((1, 4, 3), c) == ((1, 4, 3), ())
    obj.splice(0, 0, (2, 1, 2, 1), c)
    assert obj.query((1, 4, 3), c) == ((1, 7, 3), ((1, 7), (3, 7)))
    del obj
    assert all(a == b for a, b in saved)


def main(tree=None):
    edge_checks(None)
    if tree:
        edge_checks(tree)
    for name in ("steady", "local", "alternate", "switch", "sweep"):
        for label in (("flat2", "original", "tree2") if tree else ("flat2",)):
            trial(name, label, tree)


if __name__ == "__main__":
    main(run_path(argv[1])["Editable"] if len(argv) > 1 else None)
