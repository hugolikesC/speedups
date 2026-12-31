"""First-call jumps for bounded integer affine schedules."""

from math import comb
from operator import add, mul, sub


def _direct(state, steps):
    for step in steps:
        # map stops at the end of state, leaving the final entry as the bias.
        state = tuple(sum(map(mul, row, state), row[-1]) for row in step)
    return state


def _pack(row):
    return tuple((j, a) for j, a in enumerate(row) if a)


def _substitute(row, before):
    """Substitute sparse expressions from the previous simultaneous update."""
    if not row:
        return ()
    if len(row) == 1:
        j, a = row[0]
        if a == 1:
            return before[j]
        return tuple((k, a * b) for k, b in before[j])
    result = [0] * len(before)
    for j, a in row:
        for k, b in before[j]:
            result[k] += a * b
    return _pack(result)


def _period(schedule, d):
    # A final coordinate fixed at one represents the affine offsets.
    rows = [_pack(row) for row in schedule[0]]
    rows.append(((d, 1),))
    for step in schedule[1:]:
        updated = rows.copy()
        for i, row in enumerate(step):
            zeros = row.count(0)
            if zeros == d and 1 in row:
                if row[i] != 1:
                    updated[i] = rows[row.index(1)]
                continue
            # A translation only changes the final coefficient. The
            # remaining symbolic terms can be shared with the source.
            offset = row[d]
            if offset and zeros == d - 1 and 1 in row:
                j = row.index(1)
                if j != d:
                    source = rows[j]
                    if source and source[-1][0] == d:
                        offset += source[-1][1]
                        source = source[:-1]
                    updated[i] = source + ((d, offset),) if offset else source
                    continue
            updated[i] = _substitute(_pack(row), rows)
        rows = updated
    return rows


def _edits(rows):
    return [(i, row) for i, row in enumerate(rows) if row != ((i, 1),)]


def _apply(edits, values):
    result = list(values)
    for i, row in edits:
        total = 0
        for j, a in row:
            total += a * values[j]
        result[i] = total
    return tuple(result)


def _binary(matrix, edits, first, n):
    """Power the displacement recurrence z -> matrix*z + first from zero."""
    z = None
    while n:
        if n & 1:
            z = first if z is None else tuple(map(add, _apply(edits, z), first))
        n >>= 1
        if not n:
            return z
        first = tuple(map(add, first, _apply(edits, first)))
        squared = matrix.copy()
        for i, row in edits:
            squared[i] = _substitute(row, matrix)
        matrix = squared
        edits = _edits(matrix)


def _polynomial(changes, prefix, n):
    """A zero difference vector stays zero under every further linear step."""
    remaining = n - len(changes)
    last = []
    while len(changes) > 1:
        last.append(changes[-1])
        changes = [tuple(map(sub, y, x)) for x, y in zip(changes, changes[1:])]
        if not any(changes[-1]):
            # Include the last sample, then sum the backward Newton series
            # over future distances h = 1..remaining. At order k the
            # coefficient at distance h is C(h+k-1, k).
            total = list(map(add, prefix, last[0]))
            for k, vector in enumerate(last):
                factor = comb(remaining + k, k + 1)
                for j, a in enumerate(vector):
                    total[j] += factor * a
            return tuple(total)
    return None


def _displacement(matrix, first, n):
    """Sum n successive increments, each obtained by the same linear map."""
    edits = _edits(matrix)
    if not edits:
        return tuple(n * a for a in first)
    prefix = [(0,) * len(first)]
    changes = [first]
    seen = {}
    current = first
    for t in range(len(first) + 1):
        following = _apply(edits, current)
        if following == current:
            return tuple(b + (n - t) * a for b, a in zip(prefix[-1], current))
        prefix.append(tuple(map(add, prefix[-1], current)))
        if n == t + 1 or not any(following):
            return prefix[-1]

        # Equal successive differences at s and t force equal future
        # differences. Every block of length t-s gains the same drift.
        difference = tuple(map(sub, following, current))
        s = seen.get(difference)
        if s is not None:
            period = t - s
            blocks, tail = divmod(n - s, period)
            drift_count = period * blocks * (blocks - 1) // 2 + tail * blocks
            return tuple(
                base + blocks * (end - start) + drift_count * (v - u)
                for base, end, start, v, u in zip(
                    prefix[s + tail], prefix[t], prefix[s], current, changes[s]
                )
            )
        seen[difference] = t
        changes.append(following)
        current = following

    if n == len(changes):
        return tuple(map(add, prefix[-1], current))
    extrapolated = _polynomial(changes, prefix[-1], n)
    if extrapolated is not None:
        return extrapolated
    return _binary(matrix, edits, first, n)


def _periods(state, schedule, n):
    # At period boundaries, an identity field has zero increment forever.
    # Include its actual value in the first update before dropping its column.
    active = _edits(_period(schedule, len(state)))
    if not active:
        return state
    after = _apply(active, state + (1,))
    first = tuple(after[i] - state[i] for i, _ in active)
    if not any(first):
        return state
    slots = {i: slot for slot, (i, _) in enumerate(active)}
    matrix = [tuple((slots[j], a) for j, a in row if j in slots) for _, row in active]
    total = _displacement(matrix, first, n)
    result = list(state)
    for (i, _), delta in zip(active, total):
        result[i] += delta
    return tuple(result)


def advance(state, schedule, ticks):
    """Run exactly ticks individual simultaneous updates in schedule order."""
    if not ticks:
        return state
    if ticks <= len(schedule):
        return _direct(state, schedule[:ticks])
    periods, tail = divmod(ticks, len(schedule))
    if periods < 3:
        for _ in range(periods):
            state = _direct(state, schedule)
    else:
        state = _periods(state, schedule, periods)
    return _direct(state, schedule[:tail]) if tail else state
