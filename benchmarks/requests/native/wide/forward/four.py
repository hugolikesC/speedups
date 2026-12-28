"""Earliest terminal arrival by local and express shuttle connections."""

from random import Random

LINES = 12
LEGS = 6
SLOTS = 96
LAYER = LINES * SLOTS
COUNT = LEGS * LAYER
EXPRESS = COUNT - LAYER


def _compute(q, read, ask):
    # Each profile gives the earliest arrival slot for each readiness slot.
    local = read(q)
    if q < LAYER:
        return local
    row = q - q % SLOTS
    best = None
    if local is not None and local < SLOTS:
        best = ask(row - LAYER + local)
    express = read(EXPRESS + q)
    if express is not None:
        if q < 2 * LAYER:
            via = express
        elif express < SLOTS:
            via = ask(row - 2 * LAYER + express)
        else:
            via = None
        if via is not None and (best is None or via < best):
            best = via
    return best


def _profile(rng, express):
    headway = rng.randrange(5, 11) if express else rng.randrange(2, 5)
    offset = rng.randrange(headway)
    next_arrival = None
    result = [None] * SLOTS
    for departure in reversed(range(SLOTS)):
        if departure % headway == offset and rng.randrange(10):
            travel = rng.randrange(2, 5) if express else rng.randrange(1, 4)
            arrival = departure + travel
            if arrival <= SLOTS and (next_arrival is None or arrival < next_arrival):
                next_arrival = arrival
        result[departure] = next_arrival
    return result


def cases(seed):
    rng = Random(seed)
    rows = (2 * LEGS - 1) * LINES
    profiles = [_profile(rng, j >= LEGS * LINES) for j in range(rows)]
    initial = tuple(value for row in profiles for value in row)
    frames = []
    for t in range(84):
        focus = (t // 7) % LINES
        edits = {}
        if t in (21, 43, 65):
            changed = range(focus, rows, LINES)
        elif t % 3 == 1:
            line = rng.choice((focus, (focus + 1) % LINES, rng.randrange(LINES)))
            changed = (rng.randrange(2 * LEGS - 1) * LINES + line,)
        else:
            changed = ()
        for j in changed:
            replacement = _profile(rng, j >= LEGS * LINES)
            for slot, value in enumerate(replacement):
                if profiles[j][slot] != value:
                    edits[j * SLOTS + slot] = value
            profiles[j] = replacement
        start = (5 * (t // 3 + focus)) % (SLOTS - 17)
        requests = []
        for line in (focus, (focus + 1) % LINES):
            first = (LEGS - 1) * LAYER + line * SLOTS + start
            requests.extend(range(first, first + 18))
            for i in range(4):
                requests.append(first - (i + 1) * LAYER + rng.randrange(18))
        frames.append((edits, tuple(requests)))
    return {"shuttle": (initial, COUNT, _compute, frames)}


# The times 0..96 fit in one byte. A transfer at 96 or later is unavailable.
_CLOSED = 255
_PAD = bytes([_CLOSED]) * (256 - SLOTS)


class _Profiles:
    """Cache full arrival profiles for each line and boarding stop."""

    def __init__(self, initial):
        encoded = bytearray(_CLOSED if v is None else v for v in initial)
        self.rows = [encoded[i:i + SLOTS] for i in range(0, len(initial), SLOTS)]
        self.clear()

    def clear(self):
        self.profiles = [None] * (LEGS * LINES)

    def _arrivals(self, row):
        cached = self.profiles[row]
        if cached is not None:
            return cached
        local = self.rows[row]
        if row < LINES:
            result = bytes(local)
        else:
            slow = local.translate(self._arrivals(row - LINES))
            fast = self.rows[EXPRESS // SLOTS + row]
            if row >= 2 * LINES:
                fast = fast.translate(self._arrivals(row - 2 * LINES))
            result = bytes([a if a < b else b for a, b in zip(slow, fast)])
        result += _PAD
        self.profiles[row] = result
        return result

    def apply(self, edits, requests):
        if edits:
            first = {}
            for i, value in edits.items():
                row, slot = divmod(i, SLOTS)
                self.rows[row][slot] = _CLOSED if value is None else value
                origin = row if i < COUNT else row - EXPRESS // SLOTS
                line = origin % LINES
                if line not in first or origin < first[line]:
                    first[line] = origin
            for row in first.values():
                for affected in range(row, LEGS * LINES, LINES):
                    self.profiles[affected] = None
        results = []
        profiles = self.profiles
        for q in requests:
            row, slot = divmod(q, SLOTS)
            arrivals = profiles[row]
            if arrivals is None:
                arrivals = self._arrivals(row)
            value = arrivals[slot]
            results.append(None if value == _CLOSED else value)
        return tuple(results)


def special(initial, count, compute):
    """Trusted schedule implementation with line-local invalidation."""
    return _Profiles(initial)
