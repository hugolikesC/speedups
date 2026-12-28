"""Rank quick-open candidates during local file and symbol index updates."""

from random import Random


FILES = tuple(f"files_{i}" for i in range(16))
SYMBOLS = tuple(f"symbols_{i}" for i in range(16))
WINNERS = 8
MAX_COST = 3 * 31 + 4 * 31 + 31


def label():
    return "Local file and symbol quick open"


def k():
    return WINNERS


def score(item, read):
    root = item & 15
    current = read(FILES[root])
    if current < 0:
        return 0
    points = 220 if read("focus") == root else 200
    if item & 16:
        indexed = read(SYMBOLS[root])
        if indexed < 0:
            return 0
        points -= 12 + 3 * min(20, max(0, current - indexed))
    before = (item >> 5) & 31
    skipped = (item >> 10) & 31
    after = (item >> 15) & 31
    return points - 3 * before - 4 * skipped - after


def post(value):
    return min(20, max(0, (value + 5) // 10))


def cases(seed):
    rng = Random(seed)

    def draw(n):
        return int(rng.random() * n)

    def shuffled(values):
        result = list(values)
        for i in range(len(result) - 1, 0, -1):
            j = draw(i + 1)
            result[i], result[j] = result[j], result[i]
        return result

    def candidates(roots, size):
        rows = []
        for _ in range(size):
            root = roots[draw(len(roots))]
            source = 16 if draw(5) < 3 else 0
            style = draw(16)
            if style == 0:
                before = skipped = after = 0
            else:
                before = 0 if style <= 4 else 1 + draw(26)
                skipped = 0 if style <= 7 else 1 + draw(22)
                after = draw(28)
            rows.append(root | source | (before << 5) | (skipped << 10) | (after << 15))
        return rows

    def session(busy):
        roots = shuffled(range(16))
        home, others = roots[:5], roots[5:]
        current = [100 + draw(500) for _ in roots]
        indexed = [v - draw(10) if draw(6) else -1 for v in current]
        focus = home[0]
        initial = (("focus", focus), *zip(FILES, current), *zip(SYMBOLS, indexed))
        frames = []

        def refresh(items, active, updated):
            nonlocal focus
            changes = []
            if active != focus:
                focus = active
                changes.append(("focus", active))
            for r in updated:
                job = draw(8)
                if current[r] < 0:
                    current[r] = 100 + draw(500)
                    indexed[r] = -1
                    changes.extend(((FILES[r], current[r]), (SYMBOLS[r], -1)))
                elif busy and job == 0 and r != focus:
                    current[r] = -1
                    changes.append((FILES[r], -1))
                elif job < 4:
                    current[r] += 1 + draw(6 if busy else 2)
                    changes.append((FILES[r], current[r]))
                else:
                    indexed[r] = -1 if job == 7 else current[r]
                    changes.append((SYMBOLS[r], indexed[r]))
            frames.append((tuple(changes), tuple(items)))

        if busy:
            # Search across all projects during a workspace rescan. Each
            # refinement replaces the shortlist with a narrower search.
            for active in roots[:8]:
                for step in range(5):
                    hits = candidates(roots, 200 - 22 * step + draw(17))
                    refresh(hits, active, shuffled(roots)[:8 + draw(5)])
        else:
            # Keep the main query open while the background index catches
            # up. Short side searches use entirely different source roots.
            pinned = candidates(home, 144 + draw(41))
            for visit in range(5):
                active = home[draw(len(home))] if visit else home[0]
                refresh(pinned, active, ())
                refresh(pinned, active, shuffled(others)[:2])
                refresh(pinned, active, (home[draw(len(home))],))
                refresh(pinned, active, ())
                refresh(pinned, active, shuffled(home)[:2])
                refresh(pinned, active, shuffled(others)[:3])
                if visit < 4:
                    side = shuffled(others)[:4]
                    for step in range(2 + draw(2)):
                        hits = candidates(side, 180 - 32 * step + draw(20))
                        refresh(hits, side[0], shuffled(roots)[:3])
        return initial, tuple(frames)

    return {"ordinary": session(False), "adverse": session(True)}


def _heads(state):
    # Add the maximum penalty to avoid negative lookup indices. Disabled
    # groups use a zero ceiling, so all their adjusted bands remain zero.
    focus = state.get("focus", -1)
    heads = [MAX_COST] * 32
    for root, field in enumerate(FILES):
        f = state.get(field, -1)
        if f >= 0:
            h = MAX_COST + (220 if root == focus else 200)
            heads[root] = h
            version = state.get(SYMBOLS[root], -1)
            if version >= 0:
                lag = min(20, max(0, f - version))
                heads[16 + root] = h - 12 - 3 * lag
    return tuple(heads)


def _winners(bands):
    # Ascending positions inside each band give the required tie order.
    out = []
    for band in range(20, -1, -1):
        pos = bands.find(band)
        while pos >= 0:
            out.append(pos)
            if len(out) == WINNERS:
                return tuple(out)
            pos = bands.find(band, pos + 1)


def special(payload):
    initial, frames = payload
    state = dict(initial)
    # Rounding produces ten consecutive entries for each interior band.
    lookup = bytes(MAX_COST + 5) + b"".join(bytes([b]) * 10 for b in range(1, 20)) + bytes([20]) * 26
    layouts = {}
    heads = None
    result = []
    for changes, items in frames:
        if changes or heads is None:
            state.update(changes)
            heads = _heads(state)
        entry = layouts.get(items)
        if entry is None:
            bands = bytearray([lookup[heads[x & 31] - 3 * ((x >> 5) & 31)
                                      - 4 * ((x >> 10) & 31) - ((x >> 15) & 31)]
                               for x in items])
            best = _winners(bands)
            layouts[items] = [heads, bands, best, None]
        else:
            old, bands, best, groups = entry
            if old != heads:
                # Pay for a reverse index only when a layout returns in
                # another context. A group shares one effective offset.
                if groups is None:
                    groups = {}
                    for pos, x in enumerate(items):
                        cost = 3 * ((x >> 5) & 31) + 4 * ((x >> 10) & 31) + ((x >> 15) & 31)
                        groups.setdefault(x & 31, []).append((pos, cost))
                    entry[3] = groups
                last = best[-1]
                cutoff = bands[last]
                dirty = False
                for group, members in groups.items():
                    h = heads[group]
                    if h == old[group]:
                        continue
                    for pos, cost in members:
                        before = bands[pos]
                        after = lookup[h - cost]
                        if before != after:
                            bands[pos] = after
                            peak = before if before > after else after
                            if peak > cutoff or (peak == cutoff and pos <= last):
                                dirty = True
                if dirty:
                    best = _winners(bands)
                    entry[2] = best
                entry[0] = heads
        result.append(best)
    return tuple(result)
