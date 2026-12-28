"""A transfer test for ordered jump caches. Run directly for a standalone demo."""

from collections import Counter
from random import Random


def number_step(step):
    """Raw representation, carrying the next ticket number through every step."""
    def numbered(pair, item):
        state, serial = pair
        state, events = step(state, item)
        tagged = tuple(enumerate(events, serial)) if events else ()
        return (state, serial + len(tagged)), tagged
    return numbered


def number_reply(reply, serial=0):
    """Factored representation. Tag only the engine's fresh result list."""
    state, out = reply
    for j, (pos, event) in enumerate(out):
        out[j] = pos, (serial + j, event)
    return (state, serial + len(out)), out


def direct(data, capacity):
    used, out = 0, []
    for i, item in enumerate(data):
        if used + item > capacity:
            out.append((i, (len(out), used)))
            used = 0
        used += item
    return (used, len(out)), out


class Piece:
    def __init__(self, data):
        self.data = data
        self.memo = None


class Pieces:
    """Shared splice costs. No comparison of action content."""
    def __init__(self):
        self.parts = []
        self.cost = Counter()

    def _put(self, i, j, data, width):
        c = self.cost
        fresh = [Piece(data[a:a + width]) for a in range(0, len(data), width)]
        c["cells"] += len(fresh)
        c["dropped"] += j - i
        c["slots"] += len(data)
        if j - i != len(fresh):
            c["moved"] += len(self.parts) - j
        self.parts[i:j] = fresh
        return len(fresh)

    def _cut(self, rank):
        # Return the cut and the last action/state immediately before it.
        if rank == 0:
            return 0, 0
        for j, part in enumerate(self.parts):
            self.cost["locate"] += 1
            data = part.data
            if rank <= len(data):
                if rank < len(data):
                    self.cost.update(cells=2, dropped=1, slots=len(data),
                                     moved=len(self.parts) - j - 1)
                    self.parts[j:j + 1] = [Piece(data[:rank]), Piece(data[rank:])]
                return j + 1, data[rank - 1]
            rank -= len(data)
        raise IndexError

    def edit(self, pos, remove, items):
        left, before = self._cut(pos)
        right, after = self._cut(pos + remove) if remove else (left, before)
        count = self._put(left, right, items, 64)
        return left, left + count, before, after


class Blocks(Pieces):
    """Small independent jump engine. One memo per surviving piece."""
    def __init__(self, data, step):
        super().__init__()
        self.step = step
        self._put(0, 0, data, 64)

    def splice(self, pos, remove, items):
        if remove or items:
            self.edit(pos, remove, items)

    def run(self, state):
        out, base, c = [], 0, self.cost
        for piece in self.parts:
            c["probes"] += 1
            if piece.memo is not None:
                c["comparisons"] += 1
            if piece.memo is None or state != piece.memo[0]:
                start, log = state, []
                for j, item in enumerate(piece.data):
                    state, events = self.step(state, item)
                    for event in events:
                        log.append((j, event))
                c["saves"] += 1
                c["logged"] += len(log)
                piece.memo = start, state, log
            else:
                _, state, log = piece.memo
                c["hits"] += 1
            for off, event in log:
                out.append((base + off, event))
            base += len(piece.data)
        c["writes"] += len(out)
        return state, out


class Repair(Pieces):
    """One signed load checkpoint per item. Recover the widths as needed."""
    def __init__(self, capacity):
        super().__init__()
        self.cap = capacity
        self.out = []

    def _lower(self, pos):
        lo, hi = 0, len(self.out)
        while lo < hi:
            self.cost["search"] += 1
            mid = (lo + hi) // 2
            if self.out[mid][0] < pos:
                lo = mid + 1
            else:
                hi = mid
        return lo

    def change(self, pos, remove, items):
        lo, seam, before, after = self.edit(pos, remove, items)
        used, old = abs(before), abs(after)
        out = self.out[:self._lower(pos)]
        i, c = pos, self.cost
        for b in range(lo, len(self.parts)):
            untouched = b >= seam
            c["walk"] += 1
            if untouched and used == old:
                break
            data = self.parts[b].data
            for j, value in enumerate(data):
                if untouched:
                    c["tested"] += 1
                    if used == old:
                        break
                    item = -value if value < 0 else value - old
                    old = abs(value)
                else:
                    item = value
                if used + item > self.cap:
                    c["emits"] += 1
                    out.append((i, (len(out), used)))
                    used = item
                    data[j] = -used
                else:
                    used += item
                    data[j] = used
                i += 1
        c["steps"] += i - pos
        c["checkpoints"] += i - pos

        delta = len(items) - remove
        first = self._lower(i - delta)
        for j in range(first, len(self.out)):
            rank, (serial, load) = self.out[j]
            if delta or serial != len(out):
                out.append((rank + delta, (len(out), load)))
                c["retags"] += 1
            else:
                out.append(self.out[j])
        self.out = out
        c["internal"] += len(out)
        c["writes"] += len(out)
        end = abs(self.parts[-1].data[-1]) if self.parts else 0
        return (end, len(out)), out.copy()


class Trial:
    """Use exactly the same engine and actions for both state representations."""
    def __init__(self, factory, initial, capacity, factored):
        self.lift = factored
        self.count = count = Counter()

        def step(used, item):
            count["steps"] += 1
            if used + item > capacity:
                count["emits"] += 1
                return item, (used,)
            return used + item, ()

        self.engine = factory(initial, step if factored else number_step(step))

    def play(self, edit):
        if edit:
            self.engine.splice(*edit)
        if self.lift:
            reply = number_reply(self.engine.run(0))
            self.count["retags"] += len(reply[1])
            return reply
        return self.engine.run((0, 0))

    def totals(self):
        e = self.engine
        if isinstance(e, Blocks):
            stats = e.cost
        else:
            stats = vars(e.m)
            assert stats["calls"] == self.count["steps"]
        return self.count + Counter(stats)


def samples(seed):
    rng = Random(seed)
    n, cap = 3072, 120
    mixed = [rng.randint(3, 16) for _ in range(n)]
    # A separator occupies a whole carton. A prefix insertion shifts every
    # later carton serial while leaving all the same items in those cartons.
    yield "separator", cap, mixed, [(0, 0, [cap]), (0, 1, [])] * 10

    # Equal-length replacements preserve ranks but can move a cut.
    edits = []
    for _ in range(20):
        i = rng.randrange(n - 1)
        edits.append((i, 2, [rng.randint(1, 24), rng.randint(1, 24)]))
    yield "scattered", cap, mixed, edits

    # For positive p, q with p+q=cap, a leading one moves every break.
    p = rng.randint(63, 103)
    yield "phase", cap, [p, cap - p] * (n // 2), [(0, 0, [1]), (0, 1, [])] * 10


def evaluate(factory, data, cap, edits, report=True):
    direct_data = list(data)
    repair = Repair(cap)
    variants = [Trial(factory, data, cap, lift) for lift in (False, True)]
    saved = []
    calls = writes = shifted = inserted = deleted = 0
    for k, edit in enumerate([None] + edits):
        if edit:
            at, remove, items = edit
            if len(items) != remove:
                shifted += len(direct_data) - at - remove
            inserted += len(items)
            deleted += remove
            direct_data[at:at + remove] = items
        expected = direct(direct_data, cap)
        calls += len(direct_data)
        writes += len(expected[1])
        replies = [repair.change(*edit) if edit else repair.change(0, 0, data)]
        replies.extend(t.play(edit) for t in variants)
        assert all(answer == expected for answer in replies), (k, edit)
        if k in {0, 1, len(edits) // 2}:
            saved.append((expected, replies))
        if not k:
            cold = [repair.cost.copy()] + [t.totals() for t in variants]

    stats = [repair.cost] + [t.totals() for t in variants]
    assert all(s["writes"] == writes for s in stats)
    if report:
        print("direct", len(edits) + 1, calls, writes, "insert/delete/move",
              (inserted, deleted, shifted))
        for label, c, s in zip(("repair", "raw", "factored"), cold, stats):
            print(label, "cold", dict(c), "total", dict(s))
    del repair, variants
    for expected, replies in saved:
        assert all(answer == expected for answer in replies)
    return stats


def check(factory):
    # Repeated equal events at the same position must get distinct ordinals.
    def emit(state, bit):
        return state ^ bit, ("a", "a", "b") if state else ()

    seq = [1, 0, 0, 1] * 45
    carried = factory(seq, number_step(emit))
    lifted = factory(seq, emit)
    held = []
    for edit in (None, (1, 2, [0]), (0, 0, [1]), (47, 19, [1, 0])):
        if edit:
            carried.splice(*edit)
            lifted.splice(*edit)
        full = carried.run((0, 37))
        rel = number_reply(lifted.run(0), 37)
        assert full == rel
        held.append((full, (full[0], full[1].copy()), rel))
    assert held[0][0][1][:3] == [(1, (37, "a")), (1, (38, "a")), (1, (39, "b"))]
    del carried, lifted
    assert all(raw == copy == rel for raw, copy, rel in held)

    for seed in (83, 619):
        rng = Random(seed)
        n, edits = 0, []
        for j in range(250):
            at = rng.randrange(n + 1)
            remove = rng.randrange(min(n - at, 11) + 1)
            items = [rng.randint(1, 13) for _ in range(rng.randrange(12))]
            if j % 73 == 72:
                at, remove, items = 0, n, []
            edits.append((at, remove, items))
            n += len(items) - remove
        evaluate(factory, [], 13, edits, False)


def study(factory=Blocks):
    check(factory)
    for seed in (83, 619):
        for name, capacity, data, edits in samples(seed):
            print(factory.__name__, name, seed)
            evaluate(factory, data, capacity, edits)


if __name__ == "__main__":
    study()
