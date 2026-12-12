"""A four-week meeting room search, with a direct bit-parallel implementation."""

from random import Random


_ROOMS, _DAYS, _SLOTS = 20, 20, 32
_CELLS = _ROOMS * _SLOTS
# Inputs are controls, room pairs, day pairs and a day/time/room grid.
_ROSTER, _HOURS, _GRID = 5, 45, 85
# The first 20 questions check rooms. These offsets repeat for each day.
_STATUS, _NOW, _START, _COUNT, _CHOICE = 32, 672, 704, 736, 768
_TOTAL, _FIRST, _SUGGEST, _BLOCK = 800, 801, 802, 803
_MASK = (1 << _ROOMS) - 1
_REPEAT = ((1 << _CELLS) - 1) // _MASK  # A one every 20 bits.


def _compute(q, read, ask):
    if q < _ROOMS:
        i = _ROSTER + 2 * q
        if read(i) < read(0):
            return "small"
        need = read(1)
        if need and (read(i + 1) & need) != need:
            return "equipment"
        return None

    day, k = divmod(q - _ROOMS, _BLOCK)
    base = q - k
    if k < _STATUS:
        i = _HOURS + 2 * day
        return int(read(i) <= k < read(i + 1))
    if k < _NOW:
        t, r = divmod(k - _STATUS, _ROOMS)
        if not ask(base + t):
            return "closed"
        reason = ask(r)
        if reason is not None:
            return reason
        entry = read(_GRID + day * _CELLS + k - _STATUS)
        if entry == 1:
            return "preview" if read(3) else "held"
        return "booked" if entry == 2 else "free"
    if k < _START:
        t = k - _NOW
        if not ask(base + t):
            return 0
        first = base + _STATUS + t * _ROOMS
        mask = 0
        for r in range(_ROOMS):
            if ask(first + r) in ("free", "preview"):
                mask |= 1 << r
        return mask
    if k < _COUNT:
        t = k - _START
        stop = t + read(2)
        if stop > _SLOTS:
            return 0
        mask = _MASK
        for slot in range(t, stop):
            mask &= ask(base + _NOW + slot)
            if not mask:
                break
        return mask
    if k < _CHOICE:
        return ask(base + _START + k - _COUNT).bit_count()
    if k < _TOTAL:
        mask = ask(base + _START + k - _CHOICE)
        if not mask:
            return None
        pref = read(4)
        if pref is not None and mask & (1 << pref):
            return pref
        return (mask & -mask).bit_length() - 1
    if k == _TOTAL:
        return sum(ask(base + _COUNT + t) for t in range(_SLOTS))
    if k == _FIRST:
        for t in range(_SLOTS):
            if ask(base + _START + t):
                return t
        return None
    first = ask(base + _FIRST)
    return None if first is None else ask(base + _CHOICE + first)


class _Planner:
    def __init__(self, initial):
        self.info = list(initial[:_GRID])
        self.grid = bytearray(initial[_GRID:])
        self.pages = [None] * _DAYS
        self.reasons = None

    def _qualify(self):
        size, need, _, preview = self.info[:4]
        self.reasons = []
        mask = 0
        for r in range(_ROOMS):
            i = _ROSTER + 2 * r
            if self.info[i] < size:
                reason = "small"
            elif need & ~self.info[i + 1]:
                reason = "equipment"
            else:
                reason = None
                mask |= 1 << r
            self.reasons.append(reason)
        self.allowed = mask * _REPEAT
        self.table = bytes.maketrans(b"\x00\x01\x02", b"110" if preview else b"100")
        self.labels = ("free", "preview" if preview else "held", "booked")

    def _page(self, day):
        # Bit 20*t+r represents room r at time t. One shift advances all rooms.
        lo = day * _CELLS
        raw = self.grid[lo:lo + _CELLS]
        bits = int(raw.translate(self.table)[::-1], 2)
        i = _HOURS + 2 * day
        start, stop = self.info[i:i + 2]
        hours = (1 << (stop * _ROOMS)) - (1 << (start * _ROOMS))
        bits &= hours & self.allowed
        # Two runs of length covered, offset by at most covered, leave no gap.
        runs = bits
        covered = 1
        duration = self.info[2]
        while covered < duration:
            step = min(covered, duration - covered)
            runs &= runs >> (step * _ROOMS)
            covered += step

        offsets = range(0, _CELLS, _ROOMS)
        now = [(bits >> shift) & _MASK for shift in offsets]
        starts = [(runs >> shift) & _MASK for shift in offsets]
        counts = list(map(int.bit_count, starts))
        first = ((runs & -runs).bit_length() - 1) // _ROOMS if runs else None
        # Keep candidate masks for recommendations so a new favourite is cheap.
        candidates = 0 if first is None else starts[first]
        page = now + starts + counts + starts + [runs.bit_count(), first, candidates]
        self.pages[day] = page
        return page

    def apply(self, edits, requests):
        for i, value in edits.items():
            if i >= _GRID:
                pos = i - _GRID
                self.grid[pos] = value
                self.pages[pos // _CELLS] = None
            elif self.info[i] != value:
                self.info[i] = value
                if i >= _HOURS:
                    self.pages[(i - _HOURS) // 2] = None
                elif i != 4:
                    self.reasons = None  # Rebuild reports on demand.
        if not requests:
            return ()
        if self.reasons is None:
            self.pages = [None] * _DAYS
            self._qualify()

        out = []
        pref = self.info[4]
        bit = 0 if pref is None else 1 << pref
        for q in requests:
            if q < _ROOMS:
                out.append(self.reasons[q])
                continue
            d, k = divmod(q - _ROOMS, _BLOCK)
            if k >= _NOW:
                page = self.pages[d] or self._page(d)
                value = page[k - _NOW]
                if _CHOICE <= k < _TOTAL or k == _SUGGEST:
                    if value & bit:
                        value = pref
                    else:
                        value = (value & -value).bit_length() - 1 if value else None
                out.append(value)
                continue
            i = _HOURS + d * 2
            if k < _STATUS:
                out.append(int(self.info[i] <= k < self.info[i + 1]))
                continue
            t, r = divmod(k - _STATUS, _ROOMS)
            if not self.info[i] <= t < self.info[i + 1]:
                out.append("closed")
            else:
                code = self.grid[d * _CELLS + k - _STATUS]
                out.append(self.reasons[r] or self.labels[code])
        return tuple(out)


def special(initial, count, compute):
    """The layout is fixed. All answers derive from the supplied inputs."""
    return _Planner(initial)


def cases(seed: int):
    rng = Random(seed)

    def pick(n):
        return int(rng.random() * n)

    initial = [1, 0, 1, 0, None]
    for _ in range(_ROOMS):
        initial.extend((4 + 2 * pick(13), pick(8)))
    for _ in range(_DAYS):
        initial.extend((4 if pick(4) == 0 else 0, _SLOTS))
    initial.extend([0] * (_DAYS * _CELLS))
    # Leave two possible sites open for each weekly three-room event.
    sites = [(16 + pick(13), pick(_ROOMS - 5)) for _ in range(5)]
    for d in range(_DAYS):
        begin, site = sites[d % 5]
        for r in range(_ROOMS):
            t = initial[_HOURS + 2 * d] + pick(6)
            while t < _SLOTS:
                end = min(t + 1 + pick(6), _SLOTS)
                if not (site <= r < site + 6 and t < begin + 4 and begin < end):
                    code = 1 if pick(4) == 0 else 2
                    for slot in range(t, end):
                        initial[_GRID + d * _CELLS + slot * _ROOMS + r] = code
                t = end + 2 + pick(7)

    edits = [{} for _ in range(100)]
    for w, (begin, site) in enumerate(sites):
        old = [_GRID + d * _CELLS + t * _ROOMS + r
               for d in range(w, _DAYS, 5) for t in range(begin, begin + 4)
               for r in range(site, site + 3)]
        new = [cell + 3 for cell in old]
        closing = _HOURS + 2 * (w + 5) + 1
        a, b = 8 * w, 40 + 12 * w
        # Book four weeks, shorten one day and confirm while switching views.
        edits[a] = {0: 1, 1: 0, 2: 1, 3: 0, 4: site}
        edits[a + 1] = dict.fromkeys(old, 1)
        edits[a + 2] = {closing: 16 if w % 2 else initial[closing - 1]}
        edits[a + 3] = {3: 1}
        edits[a + 5] = dict.fromkeys(old, 2)
        edits[a + 6] = {3: 0}
        edits[a + 7] = {0: 6 + pick(8), 1: 1 << pick(3), 2: 2 + pick(4)}
        # Revisit, relocate all sessions, reopen the shortened day, drop the last.
        edits[b] = {0: 8, 1: 0, 2: 4, 3: 0, 4: site + 3}
        edits[b + 1] = {4: None}
        edits[b + 2] = dict.fromkeys(old, 0)
        edits[b + 2].update(dict.fromkeys(new, 2))
        edits[b + 4] = {closing: _SLOTS, 0: 1, 1: 0}
        edits[b + 5] = {0: 10 + pick(10), 1: pick(8), 2: 3 + pick(5)}
        edits[b + 7] = {_ROSTER + 2 * site + 1: pick(8)}
        edits[b + 8] = dict.fromkeys(new[-12:], 0)
        edits[b + 10] = {0: 1, 1: 0, 2: 4, 3: 1}
        edits[b + 11] = {4: site + 3}

    frames = []
    for tick, changes in enumerate(edits):
        if tick < 40 and tick % 8 == 5:
            frames.append((changes, ()))
            continue
        w, week = divmod(tick // 2 if tick < 40 else (tick - 40) // 3, 4)
        base = _ROOMS + (w + 5 * week) * _BLOCK
        focus = sites[w][0] if tick % 3 else pick(_SLOTS)
        first_cell = base + _STATUS + focus * _ROOMS
        # Header, full time strip, then the focused row with its recommendation.
        page = (base + _TOTAL, base + _FIRST, base + _SUGGEST,
                *range(base + _COUNT, base + _TOTAL),
                base + _NOW + focus, base + _START + focus,
                *range(first_cell, first_cell + _ROOMS), base + _CHOICE + focus)
        frames.append((changes, page))
    return {"room-search": (tuple(initial), _ROOMS + _DAYS * _BLOCK, _compute, frames)}
