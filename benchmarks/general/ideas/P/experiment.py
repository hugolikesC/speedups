"""Demand-driven reports with integer input intervals proved by reverse execution."""
from collections import Counter
from math import inf


# A stage selects one of two fixed (multiplier, bias, positive divisor) triples.
# A missing threshold makes the right-hand rule unconditional.
def affine(a=1, b=0, d=1):
    return None, None, (a, b, d)


def direct(program, x, work=None):
    divisions = 0
    for cut, left, right in program:
        a, b, d = left if cut is not None and x < cut else right
        x = a * x + b
        if d != 1:
            x //= d
            divisions += 1
    if work is not None:
        work["div"] += divisions
    return x


def certified(program, x, work):
    """Return the value and an inclusive source interval proving that value."""
    trace = []
    divisions = 0
    for cut, left, right in program:
        below = cut is not None and x < cut
        a, b, d = left if below else right
        trace.append((cut, below, a, b, d))
        x = a * x + b
        if d != 1:
            x //= d
            divisions += 1
    work["div"] += divisions

    lo = hi = x
    divisions = 0
    for cut, below, a, b, d in reversed(trace):
        if a == 0:
            lo, hi = -inf, inf
        else:
            # Integer preimage of lo <= floor((a * t + b) / d) <= hi.
            if lo != -inf:
                lo = lo * d - b
            if hi != inf:
                hi = (hi + 1) * d - 1 - b
            if a < 0:
                lo, hi, a = -hi, -lo, -a
            if a != 1 and lo != -inf:
                lo = -((-lo) // a)
                divisions += 1
            if a != 1 and hi != inf:
                hi //= a
                divisions += 1
        if cut is not None:
            if below:
                hi = min(hi, cut - 1)
            else:
                lo = max(lo, cut)
    work["reverse"] += len(trace)
    work["extra_div"] += divisions
    return x, (lo, hi)


def _intersection(ranges, first, stop, work):
    lo, hi = -inf, inf
    for i in range(first, stop):
        a, b = ranges[i]
        lo, hi = max(lo, a), min(hi, b)
    work["combined"] += stop - first
    return lo, hi


_GROUP = 8
MODES = ("direct", "cutoff", "flat", "path", "index", "auto")


class Report:
    """A frozen tuple of row programs with one editable integer source."""

    def __init__(self, programs, mode="auto"):
        if mode not in MODES:
            raise ValueError(mode)
        self.programs = programs
        self.mode = mode
        self.adaptive = mode == "auto"
        self.broad_miss = False
        self.work = Counter()
        self.last = self.answer = None
        self.cells = self.boxes = self.blocks = self.root = self.spare = None

    def _cutoff(self, i, x):
        # Strong direct control. If a stage meets its previous result,
        # every remaining stage on the row has exactly the same input.
        cells = self.cells[i]
        for j, (cut, left, right) in enumerate(self.programs[i]):
            a, b, d = left if cut is not None and x < cut else right
            x = a * x + b
            if d != 1:
                x //= d
                self.work["div"] += 1
            self.work["forward"] += 1
            self.work["equal"] += 1
            if x == cells[j]:
                return cells[-1]
            cells[j] = x
            self.work["cell_writes"] += 1
        return x

    def _fresh(self, x):
        w, plans = self.work, self.programs
        w["rows"] += len(plans)
        if self.mode == "cutoff":
            if self.cells is None:
                self.cells = [[None] * len(p) for p in plans]
                w["init_slots"] += sum(map(len, plans))
            result = tuple(self._cutoff(i, x) for i in range(len(plans)))
        else:
            w["forward"] += sum(map(len, plans))
            result = tuple(direct(p, x, w) for p in plans)
        if self.mode == "auto" and self.answer is not None:
            # Learn once, only after demand at two distinct source values.
            same = sum(a == b for a, b in zip(self.answer, result))
            w["pilot"] += len(plans)
            self.mode = "index" if 4 * same >= 3 * len(plans) else "direct"
        w["slots"] += len(plans)
        self.answer = result

    def _guard(self, interval, x):
        self.work["tests"] += 1
        return interval[0] <= x <= interval[1]

    def _range(self, group):
        lo = group * _GROUP
        return range(lo, min(lo + _GROUP, len(self.programs)))

    def _update(self, x):
        w, n = self.work, len(self.programs)
        initial = self.boxes is None
        indexed = self.mode in ("index", "path")
        if initial:
            self.boxes = [None] * n
            w["init_slots"] += n
            dirty = range(n)
            if indexed:
                self.blocks = [None] * ((n + _GROUP - 1) // _GROUP)
                w["init_slots"] += len(self.blocks)
                groups = range(len(self.blocks))
        else:
            if indexed:
                if self._guard(self.root, x):
                    w["root_hits"] += 1
                    self.broad_miss = False
                    return
                if self.spare is not None and self._guard(self.spare, x):
                    w["spare_hits"] += 1
                    self.broad_miss = False
                    return
                groups = [g for g, box in enumerate(self.blocks) if not self._guard(box, x)]
                w["ids"] += len(groups)
                candidates = (i for g in groups for i in self._range(g))
            else:
                candidates = range(n)
            dirty = [i for i in candidates if not self._guard(self.boxes[i], x)]
            w["ids"] += len(dirty)
            if not dirty:
                return

        # Give an adjacent equal-answer branch a chance to join. Retire on
        # the second successive broad miss before building more proofs.
        broad = not initial and 2 * len(dirty) > n
        drop = self.adaptive and self.broad_miss and broad
        self.broad_miss = broad
        w["rows"] += len(dirty)
        values = [None] * n if initial else None
        if initial:
            w["scratch"] += n
        for i in dirty:
            program = self.programs[i]
            w["forward"] += len(program)
            if drop:
                value = direct(program, x, w)
            else:
                value, interval = certified(program, x, w)
                w["boxes"] += 1
            same = not initial and self.answer[i] == value
            w["equal"] += int(not initial)
            if not drop:
                if same and self.mode != "path":
                    # Joining is exact on integers only when there is no gap.
                    w["join_checks"] += 1
                    lo, hi = self.boxes[i]
                    a, b = interval
                    if a <= hi + 1 and lo <= b + 1:
                        interval = min(lo, a), max(hi, b)
                        w["joined"] += 1
                self.boxes[i] = interval
            if same:
                continue
            if values is None:
                values = list(self.answer)
                w["scratch"] += n
            values[i] = value
        if values is not None:
            self.answer = tuple(values)
            w["slots"] += n
        if drop:
            self.mode = "direct"
            self.blocks = self.root = self.boxes = self.spare = None
            w["retired"] += 1
        elif indexed:
            for g in groups:
                r = self._range(g)
                self.blocks[g] = _intersection(self.boxes, r.start, r.stop, w)
            old = self.root
            self.root = _intersection(self.blocks, 0, len(self.blocks), w)
            if values is not None:
                self.spare = None
            elif self.adaptive:
                # The old root still proves this exact tuple. Keep a second
                # disjoint range without certifying the unobserved gap.
                w["spare_checks"] += 1
                if old[1] < self.root[0] or self.root[1] < old[0]:
                    self.spare = old
                    w["spare_writes"] += 1

    def __call__(self, x):
        self.work["requests"] += 1
        if x == self.last:
            self.work["hot"] += 1
            return self.answer
        if self.mode in ("index", "path", "flat"):
            self._update(x)
        else:
            self._fresh(x)
        self.last = x
        return self.answer


# Three applications. All branch constants are part of immutable row definitions.
_ID = (1, 0, 1)
_ZERO = (0, 0, 1)


def layout(i):
    # Viewport -> sidebar -> grid track -> optional filter pane -> card columns.
    sidebar = 1180 + (29 * i) % 160
    gap = 8 + 2 * (i % 5)
    card = 84 + (11 * i) % 117
    return ((sidebar, (1, -32, 1), (1, -224, 1)),
            affine(b=-2 * gap), affine(6 + i % 7, 0, 12),
            (560 + i % 71, (1, -20, 1), (1, -116, 1)),
            (0, _ZERO, _ID), affine(1, gap, card + gap), (1, (0, 1, 1), _ID))


def pallets(i):
    # Bill of materials. Three assembly levels have loss allowances and stock.
    path = []
    for level in range(3):
        stock = (37 * i + 13 * level) % 260
        path.extend((affine(2 + (i + level) % 3),
                     affine(101 + (i + level) % 5, 99, 100),
                     (stock, _ZERO, (1, -stock, 1))))
    case, pallet = 25 + i % 30, 35 + (i * 7) % 53
    return tuple(path) + (affine(1, case - 1, case), affine(1, pallet - 1, pallet))


def media(i):
    # Millisecond playhead -> clip-local time -> playback rate, trim and frame ID.
    offset = 100000 + (1777 * i) % 22000
    duration = 12500 + (811 * i) % 10000
    rate = (24, 25, 30, 50)[i % 4]
    direction = affine(-1, duration - 1) if i % 3 == 0 else affine(b=i % 400)
    return (affine(b=-offset), (0, _ZERO, _ID), affine(2 + i % 4, 0, 3),
            direction, (0, _ZERO, _ID), (duration, _ID, (0, duration - 1, 1)),
            affine(rate, 0, 1000))


def crossing(i):
    # abs(x) // 10000 is constant for small jumps, but changes paths at zero.
    return ((0, (-1, 0, 10000), (1, 0, 10000)), affine(b=i))


def hole(i):
    # Both sides agree, but x == 0 is a counterexample to taking their hull.
    return ((0, (0, -1, 1), _ID), (1, (1, i + 1, 1), (0, i, 1)))


def islands(i):
    # Equal results for x <= -2, x == 0 and x >= 2, separated by exceptions.
    return ((0, (-1, 0, 1), _ID), (2, (1, i, 1), (0, i, 1)))


def mixed(i):
    return islands(i) if i % 2 == 0 else (affine(0, i), affine())


def pages(start, revisions=36):
    # One change per eight frames. The edit frame itself has no requests.
    for r in range(revisions):
        x = start + r
        for ids in ((), (0,), (0, 1, 0), (2, 0), (1,), (0,),
                    (3, 0) if r % 7 == 0 else (0,), (0, 1)):
            yield x, ids


def run(plans, stream, mode):
    reports = [Report(rows, mode) for rows in plans]
    answers = tuple(tuple(reports[j](x) for j in ids) for x, ids in stream)
    total = Counter()
    for report in reports:
        total.update(report.work)
    return answers, total


def examples():
    yield "layout", layout, list(pages(1240))
    yield "pallets", pallets, list(pages(2200))
    yield "media", media, list(pages(120000))
    yield "stock", pallets, list(pages(45))
    yield "seek", media, [(120000 + (40 * r if r < 18 else 720 - 80 * (r - 18)), ids)
                          for r, ids in pages(0)]
    yield "short", pallets, [(2200 + j, (0,)) for j in range(3)]
    yield "churn", lambda i: (affine(b=i),), [(j, (0,)) for j in range(36)]
    flips = [((-1) ** j * (j + 1), (0,)) for j in range(36)]
    yield "crossing", crossing, flips
    yield "hole", hole, flips
    jumps = [(x, (0,)) for j in range(2, 14) for x in (-j, 0, j)]
    yield "islands", islands, jumps
    yield "mixed", mixed, jumps


def main():
    fields = ("requests", "hot", "rows", "forward", "div", "reverse", "extra_div", "boxes",
              "tests", "root_hits", "combined", "pilot", "equal", "cell_writes",
              "init_slots", "ids", "scratch", "slots", "join_checks", "joined",
              "spare_checks", "spare_writes", "spare_hits", "retired")
    print("case mode", *fields)
    for label, make, stream in examples():
        plans = [tuple(make(64 * p + i) for i in range(64)) for p in range(6)]
        for mode in MODES:
            answers, work = run(plans, stream, mode)
            if mode == "direct":
                reference = answers
            elif answers != reference:
                raise AssertionError((label, mode))
            print(label, mode, *(work[k] for k in fields))


if __name__ == "__main__":
    main()
