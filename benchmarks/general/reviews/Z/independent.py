"""Bounded replay for point reads on an immutable, slot-local event log."""

from dataclasses import dataclass
from itertools import product
from random import Random


@dataclass
class Work:
    probes: int = 0
    back: int = 0
    front: int = 0
    checks: int = 0
    row_maps: int = 0
    plan_maps: int = 0
    sort_cmps: int = 0
    steps: int = 0
    spans: int = 0
    peak_spans: int = 0
    peak_keys: int = 0
    pushes: int = 0
    peak_buffer: int = 0
    spills: int = 0


class Cut:
    __slots__ = ("value", "work")

    def __init__(self, value, work):
        self.value, self.work = value, work

    def __lt__(self, other):
        self.work.sort_cmps += 1
        return self.value < other.value


def gaps(rows, q, initial, step, w, cap=32):
    """Competing method. Share the previous answer across gaps for one key."""
    groups = {}
    for i, (_, key) in enumerate(q):
        groups.setdefault(key, []).append(i)
    w.plan_maps += len(q)
    w.peak_keys = len(groups)
    answers = [None] * len(q)
    for key, reads in groups.items():
        reads.sort(key=lambda i: Cut(q[i][0], w))
        prev, state = 0, initial
        for i in reads:
            end = q[i][0]
            edits = []
            for p in range(end - 1, prev - 1, -1):
                k, reset, arg = rows[p]
                w.back += 1
                w.checks += 1
                if k != key:
                    continue
                if reset:
                    state = arg
                    break
                if len(edits) == cap:
                    # Finish only the unread prefix of this gap.
                    w.spills += 1
                    w.front += p - prev
                    w.checks += p - prev
                    for j in range(prev, p):
                        slot, replace, value = rows[j]
                        if slot == key:
                            state = value if replace else step(state, value)
                    state = step(state, arg)
                    break
                edits.append(arg)
                w.pushes += 1
            w.peak_buffer = max(w.peak_buffer, len(edits))
            for arg in reversed(edits):
                state = step(state, arg)
            answers[i], prev = state, end
    return answers


def _drain(group, state, step, answers):
    edits, marks = group
    for offset, ordinal in reversed(marks):
        while len(edits) > offset:
            state = step(state, edits.pop())
        answers[ordinal] = state


def _prefix(rows, q, order, left, end, pending, initial, step, answers, w, lookback):
    # Pending keys need their state at cut 'end' as well as any earlier reads.
    active = {}
    for j in range(left):
        i = order[j]
        active[q[i][1]] = [initial, i, 0]
    for k in pending:
        active[k] = [initial, None, 0]
    w.plan_maps += left + len(pending)
    w.peak_keys = max(w.peak_keys, len(active))
    # When a dense burst fills the buffer, look just before the earliest
    # remaining cut for assignments. Remember seeds, never more edits.
    pos = 0
    first = q[order[0]][0] if left else end
    needed = len(active)
    for p in range(first - 1, max(-1, first - lookback - 1), -1):
        key, reset, arg = rows[p]
        w.probes += 1
        if reset:
            w.row_maps += 1
            cell = active.get(key)
            if cell is not None and cell[2] == 0:
                cell[0], cell[2] = arg, p + 1
                needed -= 1
                if needed == 0:
                    pos = p + 1
                    break
    w.front += end - pos
    w.row_maps += end - pos
    for j in range(left + 1):
        cut = q[order[j]][0] if j < left else end
        for p in range(pos, cut):
            k, reset, arg = rows[p]
            cell = active.get(k)
            if cell is not None and p >= cell[2]:
                cell[0] = arg if reset else step(cell[0], arg)
        pos = cut
        if j < left:
            i = order[j]
            key = q[i][1]
            answers[i], last, _ = active[key]
            w.plan_maps += 1
            if last == i:
                del active[key]
                w.plan_maps += 1
    return active


def merged(rows, q, initial, step, w, cap=32, lookback=32):
    """Share a reverse scan and save at most cap update arguments in all."""
    if cap < 0 or lookback < 0:
        raise ValueError("negative capacity")
    order = sorted(range(len(q)), key=lambda i: Cut(q[i][0], w))
    answers = [None] * len(q)
    pending = {}
    left, used = len(order), 0
    while left or pending:
        if not pending:
            pos = q[order[left - 1]][0]
        while left and q[order[left - 1]][0] == pos:
            left -= 1
            i = order[left]
            key = q[i][1]
            edits, marks = pending.setdefault(key, ([], []))
            marks.append((len(edits), i))
            w.plan_maps += 1
            w.spans += 1
        w.peak_keys = max(w.peak_keys, len(pending))
        if pos == 0:
            for group in pending.values():
                _drain(group, initial, step, answers)
            break

        pos -= 1
        key, reset, arg = rows[pos]
        w.back += 1
        w.row_maps += 1
        group = pending.pop(key, None) if reset else pending.get(key)
        if group is None:
            continue
        if reset:
            used -= len(group[0])
            _drain(group, arg, step, answers)
        elif used < cap:
            group[0].append(arg)
            used += 1
            w.pushes += 1
            w.peak_buffer = max(w.peak_buffer, used)
        else:
            # Row pos is already in hand. Earlier reads at cut pos precede it.
            w.spills += 1
            states = _prefix(rows, q, order, left, pos, pending, initial,
                             step, answers, w, lookback)
            for slot, group in pending.items():
                state = states[slot][0]
                w.plan_maps += 1
                w.checks += 1
                if slot == key:
                    state = step(state, arg)
                _drain(group, state, step, answers)
            break
    return answers


def edit(text, change):
    start, erase, insert = change
    return (text[:start] + insert + text[start + erase:])[:80]


def cases(seed):
    rng = Random(seed)

    def draw(n):
        return int(rng.random() * n)

    def patch():
        return draw(12), draw(4), bytes([65 + draw(26)]) * (1 + draw(3))

    def shuffle(seq):
        for i in range(len(seq) - 1, 0, -1):
            j = draw(i + 1)
            seq[j], seq[i] = seq[i], seq[j]
        return seq

    rows = [(100 + p, True, b"new") for p in range(4096)]
    reads = []
    for epoch in range(16):
        base = 256 * epoch
        for slot in range(4):
            rows[base + 4 * slot + draw(4)] = (slot, True, bytes([65 + epoch, 97 + slot]))
            for j in range(5):
                rows[base + 20 + 40 * j + 8 * slot + draw(8)] = (slot, False, patch())
            if epoch in (1, 5, 10, 15):
                reads.extend([(base + 80 + draw(32), slot), (base + 218 + draw(32), slot)])
    yield "bursts", rows, shuffle(reads)
    yield "missing", rows, [(4096, -1)] + reads[1:]
    yield "single", rows, shuffle([(256 * e + cut, 2) for e in range(16) for cut in (72, 220)])

    # Exactly n interleaved edits since the last four opens. Hold the final
    # cutoff fixed. Eight observations per tab divide even a dense history.
    burst = [(j % 4, False, patch()) for j in range(256)]
    for n in (32, 33, 96, 224, 232, 256):
        start = len(rows) - n
        log = rows[:start - 4] + [(k, True, b"open") for k in range(4)] + burst[:n]
        q = [(start + n * j // 8, k) for j in range(1, 9) for k in range(4)]
        yield "dense" + str(n), log, shuffle(q)


def oracle(rows, q, initial, step):
    out = []
    for cut, wanted in q:
        state = initial
        for i in range(cut):
            k, replace, arg = rows[i]
            if k == wanted:
                state = arg if replace else step(state, arg)
        out.append(state)
    return out


def check():
    # No fresh state can be inferred from None. Duplicated, reversed cuts and
    # a cut immediately before an overflow must all retain their own answers.
    def step(s, a):
        return s, a

    kinds = ((2, True, None), (3, True, 0), (2, False, 4), (3, False, 9))
    q = [(c, k) for c in range(5, -1, -1) for k in (2, 3)] + [(4, 2), (5, -1)]
    assert merged([], [], None, step, Work()) == []
    for rows in product(kinds, repeat=5):
        want = oracle(rows, q, None, step)
        for method in (gaps, merged):
            for cap in (0, 1, 3, 5):
                got = method(rows, q, None, step, Work(), cap)
                assert got == want


class Log:
    """Test-only accounting, outside the algorithms' space bounds."""
    def __init__(self, rows):
        self.rows = rows
        self.visits = []

    def __getitem__(self, i):
        self.visits.append(i)
        return self.rows[i]


def measure(method, rows, q, expected, lookback=32):
    log, w = Log(rows), Work()
    calls = 0

    def counted(text, change):
        nonlocal calls
        calls += 1
        return edit(text, change)

    if method is merged:
        got = merged(log, q, b"", counted, w, lookback=lookback)
    else:
        got = method(log, q, b"", counted, w)
    assert got == expected and all(type(v) is bytes for v in got)
    assert len(log.visits) == w.back + w.front + w.probes
    if method is merged:
        assert len(log.visits) - len(set(log.visits)) <= w.probes <= lookback
        assert w.back + w.front <= max(c for c, _ in q)
    if method not in (merged, gaps):
        assert w.steps == calls
    assert w.peak_buffer <= 32
    return got, (w.probes, w.back, w.front, calls, w.checks, w.row_maps,
                 w.plan_maps, w.sort_cmps, w.spans, w.pushes, w.spills,
                 w.peak_buffer, w.peak_keys)


def main(reference=None):
    check()
    methods = [(gaps, 32), (merged, 32)]
    if reference is not None:
        methods[:0] = [(reference.sweep, 32), (reference.bounded, 32)]
    totals, saved = {}, []
    for seed in (17, 83, 293):
        for name, rows, q in cases(seed):
            expected = oracle(rows, q, b"", edit)
            extra = [(merged, 0)] if name in ("dense33", "dense96") else []
            for method, lookback in methods + extra:
                got, counts = measure(method, rows, q, expected, lookback)
                saved.append((got, tuple(expected)))
                label = method.__name__ if lookback else "merged-L0"
                acc = totals.setdefault((name, label), [0] * len(counts))
                for i, x in enumerate(counts):
                    acc[i] = max(acc[i], x) if i >= len(counts) - 2 else acc[i] + x
    for got, saved_values in saved:
        assert tuple(got) == saved_values
    print("1024 exhaustive logs passed. Each row below covers 3 batches of 32 reads.")
    print("case method visits probes back front calls checks row_maps plan_maps sort markers pushes spills peak_buffer peak_keys")
    for (name, method), a in totals.items():
        print(name, method, sum(a[:3]), *a)


if __name__ == "__main__":
    import sys

    if len(sys.argv) == 2:
        sys.path.insert(0, sys.argv[1])
        import experiment
        main(experiment)
    else:
        main()
