"""Replay a sequence of sufficient rejection tests, repairing its alignment online."""

from itertools import islice
from operator import and_


class _Replay:
    def __init__(self, ring, base, empty):
        self.ring = ring
        self.base = base
        self.empty = empty
        self.previous = None
        self.recent = [-10] * 4
        self.changes = {}
        self.positions = None

    def miss(self, t, i, found):
        """Correct the phase and return its index, or -1 to abandon replay."""
        ring = self.ring
        if found is not None:
            gap = t - self.recent[-1]
            if gap <= 2:
                # At gap two the intervening hint was verified. It can be
                # the shared member of two pairs at different positions.
                prev = self.previous if gap == 1 else ring[i - 1]
                if prev is not None and prev != self.empty:
                    if self.positions is None:
                        self.positions = {(ring[j - 1], x): j for j, x in enumerate(ring)}
                    j = self.positions.get((prev, found))
                    if j is not None and i != j:
                        self.recent = [-10] * 4
                        self.previous = None
                        self.changes.clear()
                        return j
            if ring[i] == self.empty or self.changes.get(i) == (t - len(ring), found):
                old = ring[i]
                self.changes.pop(i, None)
                if self.positions is not None:
                    # A duplicate pair may lose a hint. Every stored hint
                    # still has to pass the actual test on the current row.
                    k = (i + 1) % len(ring)
                    self.positions.pop((ring[i - 1], old), None)
                    self.positions.pop((old, ring[k]), None)
                ring[i] = found
                if self.positions is not None:
                    self.positions[ring[i - 1], found] = i
                    self.positions[found, ring[k]] = k
            else:
                self.changes[i] = t, found
        if t - self.recent.pop(0) < 8:
            return -1
        self.recent.append(t)
        self.previous = found
        return i


def _learn(rows, out, locate, size, empty):
    """Two occurrences of an ordered witness pair suggest a possible loop."""
    history = []
    pairs = {}
    previous = None
    clean = 0
    for row in islice(rows, 2 * size + 6):
        hit = locate(row)
        out.append(hit is None)
        history.append(empty if hit is None else hit)
        if hit is None:
            clean += 1
            if clean >= 4 and 4 * clean >= len(history):
                return None
        elif previous is not None:
            pair = previous, hit
            end = pairs.get(pair)
            if end is not None:
                return _Replay(history[end:], len(out), empty)
            pairs[pair] = len(history)
        previous = hit
    return None


def _sessions(rows, out, locate, size, empty, plain):
    """Resample after unproductive windows once enough rows reject again."""
    block = size + 8
    while True:
        before = len(out)
        replay = _learn(rows, out, locate, size, empty)
        if replay is not None:
            yield replay
            if len(out) == replay.base:
                return
            if len(out) - replay.base >= len(replay.ring):
                continue
        elif len(out) == before:
            return
        while True:
            before = len(out)
            out.extend(plain(islice(rows, block)))
            if len(out) - before < block:
                return
            if out[before:].count(True) * 4 < block:
                break


def _calendar(busy, rows):
    n = len(busy)
    if n == 1:
        mask = busy[0]
        return tuple(not (mask & row[0]) for row in rows)
    # During discovery, give unseen stations priority until repeat hits
    # accumulate. Protect a leading prefix against expensive demotions.
    stations = list(range(n))
    fixed = n // 8
    repeats = 0
    seen = set()
    out = []

    def locate(row):
        nonlocal seen, repeats
        for i in stations:
            if busy[i] & row[i]:
                if seen is not None:
                    if i in seen:
                        repeats += 1
                        if repeats >= 3:
                            stations[:] = range(n)
                            seen = None
                    else:
                        seen.add(i)
                        if i >= fixed:
                            stations.remove(i)
                            stations.append(i)
                return i, busy[i]

    def plain(stream):
        return (not any(map(and_, busy, row)) for row in stream)

    for replay in _sessions(rows, out, locate, n, (0, 0), plain):
        if seen is not None:
            stations[:] = range(n)
            seen = None
        ring = replay.ring
        p = len(ring)
        phase = 0
        for row in rows:
            i, mask = ring[phase]
            if mask & row[i]:
                out.append(False)
            else:
                found = locate(row)
                out.append(found is None)
                phase = replay.miss(len(out) - 1, phase, found)
                if phase < 0:
                    break
            phase += 1
            if phase == p:
                phase = 0
    return tuple(out)


def _clip(planes, rows):
    if len(planes) == 1:
        a, b, c = planes[0]
        return tuple(a * x + b * y <= c for x, y in rows)
    # The largest certified origin-centered disk, in squared integer units.
    limit = None
    for a, b, c in planes:
        if c < 0:
            limit = -1
            break
        norm = a * a + b * b
        if norm:
            square = c * c // norm
            if limit is None or square < limit:
                limit = square
    if limit is None:
        return tuple(True for _ in rows)
    out = []

    def locate(row):
        x, y = row
        if x * x + y * y > limit:
            for plane in planes:
                a, b, c = plane
                if a * x + b * y > c:
                    return a, b, c

    def plain(stream):
        return (locate(row) is None for row in stream)

    for replay in _sessions(rows, out, locate, len(planes), (0, 0, 0), plain):
        ring = replay.ring
        p = len(ring)
        phase = 0
        for row in rows:
            a, b, c = ring[phase]
            x, y = row
            if a * x + b * y > c:
                out.append(False)
            else:
                found = locate(row)
                out.append(found is None)
                phase = replay.miss(len(out) - 1, phase, found)
                if phase < 0:
                    break
            phase += 1
            if phase == p:
                phase = 0
    return tuple(out)


def _notes(phrases, rows):
    if not all(phrases):
        return tuple(False for _ in rows)

    # Bucket the likely endpoint by a short necessary suffix. A bucket hit
    # always requires a full phrase comparison, even for singleton buckets.
    width = min(4, min(map(len, phrases)))
    tails = {}
    groups = {}
    space = b" " if isinstance(phrases[0], bytes) else " "
    for phrase in phrases:
        tails.setdefault(phrase[-width:], []).append(phrase)
        head, sep, _ = phrase.partition(space)
        groups.setdefault(head + sep, []).append(phrase)
    end = None
    out = []

    def locate(text):
        nonlocal end
        for word in tails.get(text[(end or 0) - width:end], ()):
            if text.endswith(word, 0, end):
                return word, end
        for head, group in groups.items():
            if head in text:
                for word in group:
                    index = text.rfind(word)
                    if index >= 0:
                        end = (index + len(word) - len(text)) or None
                        return word, end

    def plain(stream):
        return (locate(text) is None for text in stream)

    for replay in _sessions(rows, out, locate, len(phrases), None, plain):
        ring = replay.ring
        p = len(ring)
        phase = 0
        for text in rows:
            hint = ring[phase]
            if hint is not None and text.endswith(hint[0], 0, hint[1]):
                out.append(False)
            else:
                found = locate(text)
                out.append(found is None)
                phase = replay.miss(len(out) - 1, phase, found)
                if phase < 0:
                    break
            phase += 1
            if phase == p:
                phase = 0
    return tuple(out)


def improved(payload):
    """Return one exact acceptance Boolean per row of a sequential job."""
    kind, rules, rows = payload
    if not rules:
        return tuple(True for _ in rows)
    if kind == "notes":
        return _notes(rules, iter(rows))
    if kind == "clip":
        return _clip(rules, iter(rows))
    if kind == "calendar":
        return _calendar(rules, iter(rows))
    raise ValueError("unknown application")
