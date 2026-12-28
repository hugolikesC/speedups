"""Check full values and corrected interval ends against a fresh iterator."""

from itertools import product

from experiment import (CLOSE, MOVE, OPEN, SCALE, STAMP, TEXT, TITLE,
                        Guarded, Work, pair_jobs, plot, scenarios, section)


def reference(query, rows):
    stream = enumerate(rows, 1)
    log = []
    tail = 0

    def take(mask):
        nonlocal tail
        for end, row in stream:
            if row[0] & mask:
                log.append((end, mask))
                return row
        tail = mask
        return None

    answer = query(take)
    log.append((len(rows) + 1, tail))
    return answer, log


def verify(engine, rows):
    answer, log = reference(engine.query, rows)
    assert engine.rows == rows and engine.answer == answer
    if engine.tape is not None:
        assert len(engine.delta) <= len(engine.tape) == len(log)
        for j, (end, mask) in enumerate(engine.tape, 1):
            i = j
            while i:
                end += engine.delta.get(i, 0)
                i &= i - 1
            assert log[j - 1] == (end, mask)
    return engine.answer, answer


def exercise(query, initial, edits):
    work = Work()
    engine = Guarded(query, initial, work)
    rows = list(initial)
    saved = [verify(engine, rows)]
    for p, d, added in edits:
        assert 0 <= p <= p + d <= len(rows)
        rows[p:p + d] = added
        result = engine.apply(p, d, added, work)
        saved.append(verify(engine, rows))
        assert result == saved[-1][1]
    del engine
    assert all(result == want for result, want in saved)
    return work


def exhaustive():
    alphabet = ((OPEN, 1), (OPEN, 2), (CLOSE, 1))
    inserts = [seq for n in range(3) for seq in product(alphabet, repeat=n)]
    count = 0
    for size in range(4):
        for rows in product(alphabet, repeat=size):
            for p in range(size + 1):
                for d in range(size - p + 1):
                    for added in inserts:
                        exercise(pair_jobs, rows, [(p, d, added)])
                        count += 1
    return count


def drift():
    # Change every gap, including EOF, in permuted order. Leave one skipped
    # record per gap and then remove them all in a different order.
    rows = ((OPEN, 7), (CLOSE, 8)) * 32
    lengths = [0] * (len(rows) + 1)
    edits = []
    for turn, stride in enumerate((17, 23, 27)):
        for t in range(len(lengths)):
            j = t * stride % len(lengths)
            p = j + sum(lengths[:j])
            tag = OPEN if j % 2 else CLOSE
            new = (1 + j % 4, 1, 0)[turn]
            edits.append((p, lengths[j], ((tag, 7),) * new))
            lengths[j] = new
    work = exercise(pair_jobs, rows, edits)
    assert work.hits == len(edits) and work.runs == 1


def boundaries():
    # Same multiset, different order. Duplicate occurrences both matter.
    before = ((MOVE, 1), (MOVE, 1), (SCALE, 2), (STAMP, 0))
    after = (before[0], before[2], before[1], before[3])
    assert reference(plot, before)[0] == (4,)
    assert reference(plot, after)[0] == (3,)
    exercise(plot, before, [(0, 4, after), (0, 1, ()), (0, 3, ()), (0, 0, before)])

    # Identical inserted tags can be invisible before the title, visible
    # inside the section, or entirely unread past its closing title.
    rows = ((TITLE, "Parts"), (TEXT, "A"), (TITLE, "Other"))
    text = ((TEXT, "A"),)
    work = exercise(section, rows, [(0, 0, text), (4, 0, text), (2, 0, text)])
    assert work.hits == 2
    work = exercise(lambda take: (), rows, [(0, len(rows), ()), (0, 0, rows)])
    assert work.hits == 2 and work.headers == 0


if __name__ == "__main__":
    boundaries()
    drift()
    total = exhaustive()
    for name, query, rows, edits in scenarios():
        work = exercise(query, rows, edits)
        if name in ("identical", "dense"):
            assert work.hits == 0 and work.tests < len(edits)
    print("Passed", total, "single splices, accumulated shifts, order and scenario checks")
