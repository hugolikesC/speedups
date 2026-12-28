"""Ordered conjunction results under single-source assignments. No timing."""

from dataclasses import dataclass


@dataclass
class Work:
    rows: int = 0
    calls: int = 0
    slots: int = 0
    groups: int = 0
    guesses: int = 0
    hits: int = 0
    skips: int = 0
    stops: int = 0
    writes: int = 0
    flips: int = 0
    copies: int = 0
    stamps: int = 0
    proven: int = 0


def index(sources, rules):
    by_key = [[] for _ in sources]
    for j, (deps, _) in enumerate(rules):
        for k in deps:
            by_key[k].append(j)
    return by_key


def direct(rows, sources, rules, work):
    """Fresh short-circuit scan in declaration order."""
    out = bytearray(len(rows))
    work.rows += len(rows)
    for r, row in enumerate(rows):
        for _, test in rules:
            work.calls += 1
            if not test(row, sources):
                break
        else:
            out[r] = 1
            work.flips += 1
    work.copies += len(out)
    return bytes(out)


class Gates:
    """Keep row IDs grouped by a single failed check, or by success."""

    def __init__(self, rows, sources, rules, policy="learn"):
        self.rows = rows
        self.sources = list(sources)
        self.test = tuple(test for _, test in rules)
        self.all = range(len(rules))
        self.passed = len(rules)
        self.affected = index(sources, rules)
        self.buckets = [[] for _ in range(len(rules) + 1)]
        self.out = bytearray(len(rows))
        self.proof = [None] * len(rows)
        self.key = self.run = None
        self.policy = policy
        self.work = Work()
        self._run(range(len(rows)), None, self.all)
        self.result = bytes(self.out)
        self.work.copies += len(rows)

    def _run(self, ids, old, changed):
        w, end = self.work, self.passed
        w.groups += 1
        w.rows += len(ids)
        guess = old if old != end and self.policy != "fixed" else None
        learn = self.policy == "learn"
        missed = False
        for r in ids:
            row = self.rows[r]
            candidates = self.all
            if old == end:
                candidates = changed
            elif old is not None and self.proof[r] is self.run:
                # This row passed before an earlier edit to the same key.
                candidates = changed
                w.proven += 1
            bad = end
            if guess is not None:
                w.guesses += 1
                w.calls += 1
                if not self.test[guess](row, self.sources):
                    w.hits += 1
                    bad = guess
            if bad == end:
                for j in candidates:
                    if j == guess:
                        w.skips += 1
                        continue
                    w.calls += 1
                    if not self.test[j](row, self.sources):
                        bad = j
                        break
            if learn and bad != end:
                # Passing rows must test every candidate in any order.
                # Only failed rows supply evidence about rejection order.
                miss = guess is not None and bad != guess
                if miss and missed:
                    w.stops += 1
                    learn, guess = False, None
                else:
                    guess = bad
                missed = miss
            self.buckets[bad].append(r)
            w.writes += 1
            if (old == end) != (bad == end):
                if old == end:
                    self.proof[r] = self.run
                    w.stamps += 1
                self.out[r] = bad == end
                w.flips += 1

    def change(self, key, value):
        self.sources[key] = value
        changed = self.affected[key]
        if not changed:
            return self.result
        if self.key != key:
            self.key, self.run = key, object()
        # Detach all affected groups before reassigning any row.
        waiting = []
        w = self.work
        w.slots += len(changed) + 1
        for old in (*changed, self.passed):
            if self.buckets[old]:
                waiting.append((old, self.buckets[old]))
                self.buckets[old] = []
        before = w.flips
        for old, ids in waiting:
            self._run(ids, old, changed)
        if w.flips != before:
            self.result = bytes(self.out)
            w.copies += len(self.out)
        return self.result


class Table:
    """Alternative incremental baseline. Keep every Boolean and failure count."""

    def __init__(self, rows, sources, rules):
        self.rows = rows
        self.sources = list(sources)
        self.test = tuple(test for _, test in rules)
        self.affected = index(sources, rules)
        self.bits = [bytearray(len(rows)) for _ in rules]
        self.failures = [0] * len(rows)
        self.out = bytearray(len(rows))
        self.work = Work()
        self.result = b""
        self._refresh(range(len(rules)), True)

    def _refresh(self, changed, initial=False):
        w = self.work
        w.rows += len(self.rows)
        before = w.flips
        for r, row in enumerate(self.rows):
            n = self.failures[r]
            for j in changed:
                w.calls += 1
                fail = not self.test[j](row, self.sources)
                n += fail - self.bits[j][r]
                self.bits[j][r] = fail
                w.writes += 1
            self.failures[r] = n
            if self.out[r] != (n == 0):
                self.out[r] = n == 0
                w.flips += 1
        if initial or w.flips != before:
            self.result = bytes(self.out)
            w.copies += len(self.out)
        return self.result

    def change(self, key, value):
        self.sources[key] = value
        if self.affected[key]:
            self._refresh(self.affected[key])
        return self.result


def categorical(case):
    # Each byte encodes the allowed categories for one check on a row.
    # Twelve local controls and a shared offset feed 96 checks.
    def make_test(j, k):
        def accepts(row, values):
            return bool(row[j] & (1 << ((values[k] + values[12]) % 8)))
        return accepts

    rules = [((j % 12, 12), make_test(j, j % 12)) for j in range(96)]
    rows = []
    for exempt in range(8):
        for phase in range(8):
            for k in range(12):
                row = bytearray([255]) * 96
                for value in range(8):
                    if value != exempt:
                        j = 12 * ((phase + value) % 8) + k
                        row[j] ^= 1 << value
                if case == "mixed":
                    # Other fields can independently reject the same row.
                    second = (k + phase + 1) % 12
                    j = 12 * ((exempt + phase) % 8) + second
                    row[j] &= (0x55 if k % 2 else 0xF0)
                rows.append(bytes(row))
    changes = [(12, i % 8) for i in range(1, 17)] if case == "broad" else [
        (k, i) for i in range(1, 5) for k in range(12)]
    if case == "mixed":
        changes = [(12 if t % 5 == 2 else k, (t // 5 + 1) % 8 if t % 5 == 2 else i)
                   for t, (k, i) in enumerate(changes)]
    return rows, [0] * 13, rules, changes


def adverse(kind):
    # Negative controls, including a switch hidden by a different failure.
    def test(j, k):
        return lambda row, values: bool(row[j] & (1 << values[k]))

    keys = list(range(96)) if kind in ("toggle", "interleave") else [0] * 96
    rules = [((k,), test(j, k)) for j, k in enumerate(keys)]
    rows = []
    for i in range(192 if kind == "pairs" else 128):
        row = bytearray([3]) * 96
        if kind in ("toggle", "interleave"):
            row[0] = 1
        if kind == "interleave" and i % 2:
            row[1] = 1
        if kind == "pairs":
            row[i % 96] ^= 1
            row[0] ^= 2
        if kind == "alternate":
            row[:2] = (1, 2) if i % 2 else (2, 1)
        rows.append(bytes(row))
    changes = [(0, i % 2) for i in range(1, 13)]
    if kind == "interleave":
        changes = [(0, 1), (1, 1), (0, 0), (1, 0)] * 3
    if kind == "pairs":
        changes = [(0, 1)]
    return rows, [0] * (max(keys) + 1), rules, changes


def compare(rows, sources, rules, changes):
    sources = list(sources)
    engines = dict(table=Table(rows, sources, rules),
                   fixed=Gates(rows, sources, rules, "fixed"),
                   sticky=Gates(rows, sources, rules, "sticky"),
                   learn=Gates(rows, sources, rules))
    initial = dict(direct=Work())
    answer = direct(rows, sources, rules, initial["direct"])
    saved = []
    for name, engine in engines.items():
        assert engine.result == answer
        initial[name] = engine.work
        engine.work = Work()
    edits = dict(direct=Work(), **{k: v.work for k, v in engines.items()})
    for key, value in changes:
        sources[key] = value
        answer = direct(rows, sources, rules, edits["direct"])
        for name, engine in engines.items():
            result = engine.change(key, value)
            assert result == answer, (name, key, value)
            saved.append((result, answer))
    assert all(old == want for old, want in saved)
    return initial, edits


def main():
    print("phase method", *vars(Work()))
    for case in ("local", "broad", "mixed", "all-pass", "alternate", "toggle",
                 "interleave", "pairs"):
        problem = (categorical(case) if case in ("local", "broad", "mixed")
                   else adverse(case))
        rows, sources, rules, changes = problem
        print(case, len(rows), len(sources), len(rules),
              sum(len(deps) for deps, _ in rules), len(changes))
        for phase, report in zip(("init", "edit"), compare(*problem)):
            for name, work in report.items():
                print(phase, name, *vars(work).values())


if __name__ == "__main__":
    main()
