"""A density baseline and a two-root extension for filtered byte columns."""

from dataclasses import dataclass
from itertools import product

DOMAIN = bytes(range(256))


@dataclass
class Work:
    traffic: int = 0
    calls: int = 0
    lookups: int = 0
    deletions: int = 0
    scratch: int = 0
    sets: int = 0
    pairs_max: int = 0
    choices: int = 0
    updates: int = 0

    def translate(self, src, table, drop=b""):
        result = src.translate(table, drop)
        self.calls += 1
        self.traffic += len(src) + len(result)
        self.lookups += table is not None
        self.deletions += len(drop)
        return result

    def link(self, root, child):
        table = bytes.maketrans(root, child)
        self.calls += 1
        self.traffic += len(root) + len(child) + len(table)
        self.pairs_max += len(root)
        return table if self.translate(root, table) == child else None


class Columns:
    """Use the preceding nonempty input's density. Optionally factor the maps."""

    def __init__(self, tables, drop, factor=False):
        self.tables, self.drop = tables, drop
        self.roots = range(len(tables))
        self.links = ()
        self.take_roots = not drop or len(tables) == 1
        self.setup, self.run = Work(), Work()
        if factor and not self.take_roots:
            self._factor()

    def _factor(self):
        w = self.setup
        live = w.translate(DOMAIN, None, self.drop)
        if not live:
            self.roots = ()
            return
        fields = [w.translate(live, t) for t in self.tables]
        sizes = [len(set(f)) for f in fields]
        w.sets = len(live) * len(fields)
        pending = list(self.roots)
        roots, links = [], []
        while pending and len(roots) < 2:
            w.choices += len(pending) - 1
            root = max(pending, key=sizes.__getitem__)
            roots.append(root)
            unresolved = []
            for j in pending:
                if j == root:
                    continue
                table = w.link(fields[root], fields[j])
                if table is None:
                    unresolved.append(j)
                else:
                    links.append((j, root, table))
            pending = unresolved
        if not pending:
            self.roots, self.links = tuple(roots), tuple(links)
            self.take_roots = len(roots) == 1

    def apply(self, data):
        w = self.run
        n, k = len(data), len(self.tables)
        if not n or not self.roots or self.drop == DOMAIN:
            return (b"",) * k
        if self.take_roots:
            first = self.roots[0]
            key = w.translate(data, self.tables[first], self.drop)
            m = len(key)
            if not m:
                out = (b"",) * k
            else:
                columns = [None] * k
                columns[first] = key
                for j in self.roots:
                    if j != first:
                        columns[j] = w.translate(data, self.tables[j], self.drop if m < n else b"")
                for j, root, table in self.links:
                    columns[j] = w.translate(columns[root], table)
                out = tuple(columns)
        else:
            ids = w.translate(data, None, self.drop)
            m = len(ids)
            w.scratch += m
            out = tuple(w.translate(ids, t) for t in self.tables) if m else (b"",) * k
        r = len(self.roots)
        if r > 1 and self.drop:
            self.take_roots = (r - 1) * (n - m) <= 2 * m
            w.updates += 1
        return out


def oracle(data, tables, drop):
    rows = [tuple(t[x] for t in tables) for x in data if x not in drop]
    return tuple(bytes(row[j] for row in rows) for j in range(len(tables)))


def cases():
    # All three encodings use the same 168 source labels, with reserved gaps.
    drop = DOMAIN[:32] + DOMAIN[200:]
    values = [(x - 32) % 168 for x in DOMAIN]
    scores = tuple(bytes(x // d for x in values) for d in (14, 2))
    local = [(x + 9) % 168 for x in values]
    schedule = (bytes(x // 24 >= 5 for x in local), bytes(x % 24 // 6 for x in local),
                bytes(x // 24 for x in local), bytes(x % 24 for x in local))
    sizes = (bytes(x % 6 for x in values), bytes(x // 6 % 7 for x in values),
             bytes(x // 42 for x in values))
    for name, tables, n, counts in (
        ("scores", scores, 4200, [1400] * 8),
        ("cold", scores, 600, [200]),
        ("schedule", schedule, 4200, [2520] * 8),
        ("sparse", schedule, 4200, [35] * 8),
        ("alternating", schedule, 4200, [4200, 35] * 4),
        ("dimensions", sizes, 4200, [4199] * 8),
    ):
        batches = []
        for offset, m in enumerate(counts):
            data = bytes(32 + (37 * j + offset) % 168 if (19 * j + offset) % n < m
                         else drop[j % len(drop)] for j in range(n))
            batches.append(data)
        yield name, tables, drop, batches, counts


def exhaustive(target=None):
    # Four live inputs. Two independent binary partitions, then a third one
    # across them, can force the full fallback. Input zero is excluded, but
    # output zero must survive.
    live = (1, 17, 93, 255)
    drop = bytes(x for x in DOMAIN if x not in live)
    options = []
    for image in product((0, 255), repeat=4):
        t = bytearray(256)
        for x, y in zip(live, image):
            t[x] = y
        options.append(bytes(t))
    totals = [0] * 4
    for tables in product(options, repeat=3):
        a, b = Columns(tables, drop), Columns(tables, drop, True)
        plans = [a, b]
        # Compute the minimum cover independently by testing all singletons/pairs.
        def covers(roots):
            return all(any(all(r[x] != r[y] or t[x] == t[y] for x in live for y in live)
                           for r in roots) for t in tables)

        need = 1 if any(covers([t]) for t in tables) else (
            2 if any(covers(tables[:i] + tables[i+1:]) for i in range(3)) else 3)
        assert len(b.roots) == need
        totals[need] += 1
        if target:
            other = target.prepare(tables, drop)
            assert (other.key is not None) == (need == 1)
            plans.append(other)
        saved = []
        for data in (bytes(live), b"\xff\x11\0\x01\x11\x5d", b"", bytes(7), b"\x5d"):
            expected = oracle(data, tables, drop)
            for plan in plans:
                result = plan.apply(data)
                assert result == expected and all(type(c) is bytes for c in result)
                saved.append((result, expected))
        del plans, a, b, plan
        if target:
            del other
        assert all(result == expected for result, expected in saved)
    print("binary triples by root count", totals[1:])


def edges(target=None):
    checked = 0
    for tables in ((DOMAIN,), (DOMAIN[::-1], DOMAIN, DOMAIN)):
        for drop in (b"", DOMAIN, DOMAIN[::-1], b"\x00" * 257, b"\xff\x01"):
            plans = [Columns(tables, drop), Columns(tables, drop, True)]
            if target:
                plans.append(target.prepare(tables, drop))
            for data in (b"", DOMAIN, b"\x00" * 9, DOMAIN[::-1], b"\xff\x01\xff"):
                expected = oracle(data, tables, drop)
                assert all(p.apply(data) == expected for p in plans)
                checked += 1
    print("edge cases", checked)


def main(target=None):
    for name, tables, drop, batches, counts in cases():
        base, split = Columns(tables, drop), Columns(tables, drop, True)
        if target:
            setup, run = target.Counts(), target.Counts()
            plan = target.prepare(tables, drop, setup)
        saved = []
        direct = staged = keyed = 0
        for data, m in zip(batches, counts):
            expected = oracle(data, tables, drop)
            assert len(expected[0]) == m
            n, k = len(data), len(tables)
            direct += k * (n + m)
            staged += n + (2 * k + 1) * m
            keyed += n + (2 * k - 1) * m
            actual = [base.apply(data), split.apply(data)]
            if target:
                actual.append(plan.apply(data, run))
                assert target.expand(data, tables, drop) == expected
            assert all(reply == expected for reply in actual)
            saved.append((actual, expected))
        print(name, "direct/staged", direct, staged, "base", base.run, "roots", tuple(split.roots),
              "split setup", split.setup, "split run", split.run)
        del base, split
        if target:
            assert run.movement() == (keyed if plan.key is not None else staged)
            if plan.key is not None:
                best = min(direct, staged)
                assert (best - keyed) * k * k <= (k - 1) * best
            print(" target setup", setup, "run", run)
            del plan
        assert all(reply == expected for actual, expected in saved for reply in actual)
    exhaustive(target)
    edges(target)


if __name__ == "__main__":
    main()
