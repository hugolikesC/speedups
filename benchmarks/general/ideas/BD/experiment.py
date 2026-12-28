"""Exact reuse for forward queries on a sequence edited by splices."""

from dataclasses import dataclass
from random import Random


@dataclass
class Work:
    runs: int = 0
    takes: int = 0
    reads: int = 0
    tests: int = 0
    hits: int = 0
    steps: int = 0
    probes: int = 0
    guards: int = 0
    headers: int = 0
    writes: int = 0
    built: int = 0
    retired: int = 0


def direct(query, rows, work, tape=None):
    """Run the query from scratch. Optional recording uses exclusive ends."""
    pos = tail = 0

    def take(mask):
        nonlocal pos, tail
        work.takes += 1
        while pos < len(rows):
            row = rows[pos]
            pos += 1
            if row[0] & mask:
                if tape is not None:
                    tape.append((pos, mask))
                return row
        tail = mask
        return None

    work.runs += 1
    result = query(take)
    work.reads += pos
    if tape is not None:
        tape.append((len(rows) + 1, tail))
        work.built += len(tape)
    return result


class Guarded:
    """Own the stream. Pass each replacement as a tuple of immutable rows."""

    def __init__(self, query, rows, work):
        self.query = query
        self.rows = list(rows)
        self.tape = []
        self.delta = {}
        self.losses = self.cooldown = 0
        self.answer = direct(query, self.rows, work, self.tape)

    def _unchanged(self, p, removed, added, work):
        # Binary lift over original ends plus sparse Fenwick corrections.
        work.tests += 1
        m = len(self.tape)
        i = drift = 0
        step = 1 << (m.bit_length() - 1)
        work.steps += m.bit_length()
        while step:
            j = i + step
            if j <= m:
                work.probes += 1
                shift = drift + self.delta.get(j, 0)
                end = self.tape[j - 1][0] + shift
                if end <= p:
                    i, drift = j, shift
                else:
                    limit = end  # last rejection is the first end after p
            step >>= 1

        if p + removed >= limit:
            return False
        work.guards += 1
        mask = self.tape[i][1]
        if mask:
            for tag, _ in added:
                work.headers += 1
                if tag & mask:
                    return False

        change = len(added) - removed
        if change:
            j = i + 1
            while j <= m:
                work.writes += 1
                self.delta[j] = self.delta.get(j, 0) + change
                j += j & -j
        return True

    def apply(self, p, removed, added, work):
        self.rows[p:p + removed] = added
        if self.tape is not None:
            if self._unchanged(p, removed, added, work):
                work.hits += 1
                self.losses = 0
                return self.answer
            work.retired += len(self.tape) + len(self.delta)
            self.tape = None
            self.delta = {}
            self.losses += 1
            if self.losses == 2:
                self.cooldown = 6
                self.losses = 0

        if self.cooldown:
            self.cooldown -= 1
        else:
            self.tape = []
        self.answer = direct(self.query, self.rows, work, self.tape)
        return self.answer


# Three separate tag vocabularies. All results retain order and multiplicity.
TITLE, TEXT, NOTE = 1, 2, 4


def section(take):
    while (row := take(TITLE)) is not None:
        if row[1] == "Parts":
            break
    else:
        return ()
    lines = []
    while (row := take(TITLE | TEXT)) is not None and row[0] == TEXT:
        lines.append(row[1])
    return tuple(lines)


OPEN, CLOSE = 1, 2


def pair_jobs(take):
    pairs = []
    while (job := take(OPEN)) is not None:
        finish = take(CLOSE)
        pairs.append((job[1], None if finish is None else finish[1]))
        if finish is None:
            break
    return tuple(pairs)


MOVE, SCALE, STAMP, COMMENT = 1, 2, 4, 8


def plot(take):
    x = 0
    points = []
    while (row := take(MOVE | SCALE | STAMP)) is not None:
        op, v = row
        if op == MOVE:
            x += v
        elif op == SCALE:
            x *= v
        else:
            points.append(x + v)
    return tuple(points)


def scattered(block, prefix=(), suffix=()):
    """Insert, replace farther right, delete, and occasionally edit slot zero."""
    rows = prefix + block * 128 + suffix
    changes = []
    for r in range(6):
        for t in range(4):
            a = len(prefix) + (17 * (4 * r + t) % 64) * len(block)
            b = a + 64 * len(block)
            changes.extend([(a + 1, 0, (block[1],)),
                            (b + 2, 1, ((block[1][0], 50 + t),)),
                            (a + 1, 1, ())])
        changes.append((len(prefix) + 13 * r * len(block), 1,
                        ((block[0][0], 100 + r),)))
    return rows, changes


def scenarios():
    yield "document", section, *scattered(
        ((TEXT, 5), (NOTE, 0), (TEXT, 5), (TEXT, 7)),
        ((TEXT, 5),) * 128 + ((TITLE, "Parts"),),
        ((TITLE, "Index"),) + ((TEXT, 1),) * 64)
    jobs, modifications = scattered(((OPEN, 2), (OPEN, 3), (CLOSE, 4), (CLOSE, 4)))
    yield "jobs", pair_jobs, jobs, modifications
    block = ((MOVE, 3), (COMMENT, 9), (SCALE, -1), (STAMP, 0))
    rows, changes = scattered(block)
    yield "plotter", plot, rows, changes

    # Choose positions and tags without consulting the query or its trace.
    rng = Random(1)
    n = len(jobs)
    mixed = []
    for _ in range(96):
        p = int(rng.random() * n)
        deleted = int(rng.random() < 0.7)
        tag = OPEN if rng.random() < 0.5 else CLOSE
        added = ((tag, 8),) if not deleted or rng.random() < 0.6 else ()
        mixed.append((p, deleted, added))
        n += len(added) - deleted
    yield "mixed", pair_jobs, jobs, mixed

    # Dense edits force invalidations. Same-value rewrites also fail the proof.
    yield "dense", plot, rows, [(0, 1, ((MOVE, 10 + i),)) for i in range(48)]
    yield "identical", plot, rows, [(0, 1, rows[:1])] * 48
    # The first addition is relevant only at the last header checked.
    hidden = ((COMMENT, 1),) * 256
    burst = hidden[:-1] + ((MOVE, 7),)
    yield "late-match", plot, hidden + rows, [(0, len(hidden), burst)]


def compare(name, query, initial, changes):
    rows = list(initial)
    cold, setup = Work(), Work()
    engine = Guarded(query, initial, setup)
    original = direct(query, rows, cold)
    assert engine.answer == original
    assert (cold.runs, cold.takes, cold.reads) == (setup.runs, setup.takes, setup.reads)
    base, cached = Work(), Work()
    removed = inserted = shifted = outputs = made = 0
    for p, d, added in changes:
        removed += d
        inserted += len(added)
        if d != len(added):
            shifted += len(rows) - p - d
        rows[p:p + d] = added
        want = direct(query, rows, base)
        runs = cached.runs
        got = engine.apply(p, d, added, cached)
        assert got == want
        outputs += len(want)
        if cached.runs != runs:
            made += len(got)
    assert rows == engine.rows
    live = len(engine.tape or ()) + len(engine.delta)
    print(name, "n", len(initial), "edits", len(changes),
          "removed/inserted/shifted", (removed, inserted, shifted))
    print("  setup", setup)
    print("  direct", base, "output entries made", outputs)
    print("  cached", cached, "output entries made", made, "live index entries", live)


if __name__ == "__main__":
    for case in scenarios():
        compare(*case)
