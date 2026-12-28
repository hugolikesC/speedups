"""Online Boolean queries with per-predicate invalidation rules."""


def _two_states(cells, words, edits, symbols):
    # One lane per possible assignment of the relevant transitions. Column
    # j is the truth vector for bit j of the assignment number.
    lanes = 1 << (2 * len(symbols))
    columns = [0] * 32
    selectors = [0] * 32
    index = 0
    bit = 1
    for symbol in symbols:
        for key in (symbol, 16 + symbol):
            selectors[key] = bit
            if cells[key] & 1:
                index |= bit
            ones = 0
            for i in range(bit, lanes, 2 * bit):
                ones |= ((1 << bit) - 1) << i
            columns[key] = ones
            bit *= 2

    accepted = 0
    for word in words:
        states = 0
        for symbol in word:
            states = (~states & columns[symbol]) | (states & columns[16 + symbol])
        accepted |= states
    lookup = tuple(bool(accepted & (1 << i)) for i in range(lanes))
    out = []
    for key, value in edits:
        mask = selectors[key]
        if value & 1:
            index |= mask
        else:
            index &= ~mask
        out.append(lookup[index])
    return tuple(out)


def _machine(cells, words, edits):
    if len(cells) == 32:
        symbols = {symbol for word in words for symbol in word}
        if len(symbols) <= 3:
            return _two_states(cells, words, edits, symbols)

    moves = list(cells)
    words = list(words)
    last = [0] * len(moves)
    floor = serial = 0
    answer = False
    out = []
    for key, value in edits:
        old = moves[key]
        moves[key] = value
        if last[key] >= floor and (not floor or old != value):
            # If all words fail, all reads since this search started matter.
            floor = serial + 1
            answer = False
            for j, word in enumerate(words):
                serial += 1
                state = 0
                for symbol in word:
                    edge = 16 * state + symbol
                    last[edge] = serial
                    state = moves[edge]
                if state & 1:
                    # Only the last word's reads matter for a positive result.
                    floor = serial
                    answer = True
                    words[0], words[j] = word, words[0]
                    break
        out.append(answer)
    return tuple(out)


def _plans(cells, plans, edits):
    times = list(cells)
    plans = list(plans)
    last = [0] * len(times)
    floor = serial = 0
    answer = False
    out = []
    for key, value in edits:
        old = times[key]
        times[key] = value
        # Shortening a feasible plan preserves success. Lengthening a
        # failed prefix cannot make it meet the missed deadline.
        if last[key] >= floor and (not floor or (value > old if answer else value < old)):
            floor = serial + 1
            answer = False
            for j, plan in enumerate(plans):
                serial += 1
                finish = 0
                for job, release, deadline in plan:
                    last[job] = serial
                    if finish < release:
                        finish = release
                    finish += times[job]
                    if finish > deadline:
                        break
                else:
                    answer = True
                    floor = serial
                    plans[0], plans[j] = plan, plans[0]
                    break
        out.append(answer)
    return tuple(out)


def _cross(p, q, positive):
    x, y = p
    u, v = q
    if y <= 0 < v:
        return (x * v > u * y) == positive
    if v <= 0 < y:
        return (x * v < u * y) == positive
    return False


def _index(points, rings, side, positive):
    incident = {}
    odd = 0
    for j, ring in enumerate(rings):
        if side is not None and side.isdisjoint(ring):
            continue
        bit = 1 << j
        a = ring[-1]
        for b in ring:
            if a != b and (side is None or a in side or b in side):
                incident.setdefault(a, []).append((b, bit))
                incident.setdefault(b, []).append((a, bit))
                if _cross(points[a], points[b], positive):
                    odd ^= bit
            a = b
    return incident, odd


def _rings(cells, rings, edits):
    points = list(cells)
    # A closed walk changes y half-planes an even number of times. The
    # complementary ray (x <= 0) therefore has the same crossing parity.
    side = {i for i, (x, _) in enumerate(points) if x <= 0}
    positive = 2 * len(side) > len(points)
    if positive:
        side = set(range(len(points))) - side
    incident, odd = _index(points, rings, side, positive)
    out = []
    for key, value in edits:
        old = points[key]
        points[key] = value
        if side is not None and (value[0] > 0) == positive and key not in side:
            # An omitted edge may now matter. Upgrade once for the rest
            # of this job, including the point just changed.
            side = None
            incident, odd = _index(points, rings, None, positive)
        else:
            for other, bit in incident.get(key, ()):
                p = points[other]
                if _cross(old, p, positive) != _cross(value, p, positive):
                    odd ^= bit
        out.append(bool(odd))
    return tuple(out)


def competitor(payload):
    kind, cells, candidates, edits = payload
    if not edits:
        return ()
    if not candidates:
        return (False,) * len(edits)
    if kind == "automaton":
        return _machine(cells, candidates, edits)
    if kind == "schedule":
        return _plans(cells, candidates, edits)
    if kind == "coverage":
        return _rings(cells, candidates, edits)
    raise ValueError(kind)
