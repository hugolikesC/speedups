"""Online display maintenance using the structure of each row computation."""


def competitor(payload):
    kind, initial, rows, edits = payload
    if kind == 'caption':
        return _text(list(initial), rows, edits)
    if kind == 'parcel':
        return _routes(list(initial), rows, edits)
    if kind == 'booking':
        return _slots(list(initial), rows, edits)
    raise ValueError('unknown display')


def _layout(widths, row):
    limit, words = row
    if not words:
        return (), 0
    cuts = []
    line = -1
    for pos, word in enumerate(words):
        w = widths[word]
        line += 1 + w
        if line > limit and pos:
            cuts.append(pos)
            line = w
    return tuple(cuts), line


def _text(widths, rows, edits):
    # Only word widths change. Record each (word, row) edge once.
    uses = [[] for _ in widths]
    for j, (_, words) in enumerate(rows):
        for word in set(words):
            uses[word].append(j)
    live = [_layout(widths, row) for row in rows]
    frame = tuple(live)
    frames = [frame]
    active = None
    variants = {}
    for word, width in edits:
        old = widths[word]
        if old != width:
            widths[word] = width
            affected = uses[word]
            if affected:
                # As long as only this word changes, a width identifies a
                # complete frame already retained in the required output.
                if word != active:
                    active = word
                    variants.clear()
                    variants[old] = frame
                cached = variants.get(width)
                if cached is None:
                    if live is None:
                        live = list(frame)
                    for j in affected:
                        live[j] = _layout(widths, rows[j])
                    frame = tuple(live)
                    variants[width] = frame
                else:
                    frame = cached
                    live = None
        frames.append(frame)
    return tuple(frames), tuple(widths)


def _routes(legs, rows, edits):
    riders = [set() for _ in legs]
    times = []
    for j, (at, t) in enumerate(rows):
        while at >= 0:
            riders[at].add(j)
            at, opens, travel = legs[at]
            t = (opens if t < opens else t) + travel
        times.append(t)
    frame = tuple(times)
    frames = [frame]
    for i, new in edits:
        old = legs[i]
        if new != old:
            legs[i] = new
            group = riders[i]
            if group:
                # A reroute moves the entire group between shared tails,
                # even if waiting at a later leg masks all time changes.
                if old[0] != new[0]:
                    at = old[0]
                    while at >= 0:
                        riders[at].difference_update(group)
                        at = legs[at][0]
                    at = new[0]
                    while at >= 0:
                        riders[at].update(group)
                        at = legs[at][0]
                for j in group:
                    at, t = rows[j]
                    while at >= 0:
                        at, opens, travel = legs[at]
                        t = (opens if t < opens else t) + travel
                    times[j] = t
                frame = tuple(times)
        frames.append(frame)
    return tuple(frames), tuple(legs)


def _first(capacity, start, stop, people, length):
    remaining = length
    for pos in range(start, stop):
        if capacity[pos] < people:
            remaining = length
        else:
            remaining -= 1
            if not remaining:
                return pos + 1 - length
    return None


def _slots(capacity, rows, edits):
    # A row only needs notifications through the end of its first solution.
    # Extend this prefix when necessary. Never register an edge twice.
    interested = [[] for _ in capacity]
    answers = [None] * len(rows)
    watched = [0] * len(rows)
    for j, (start, stop, people, length) in enumerate(rows):
        if stop - start < length:
            continue
        remaining = length
        for pos in range(start, stop):
            interested[pos].append(j)
            if capacity[pos] < people:
                remaining = length
            else:
                remaining -= 1
                if not remaining:
                    answers[j] = pos + 1 - length
                    break
        watched[j] = pos + 1
    frame = tuple(answers)
    frames = [frame]
    for i, value in edits:
        old = capacity[i]
        if value != old:
            capacity[i] = value
            dirty = False
            for j in interested[i]:
                start, stop, people, length = rows[j]
                best = answers[j]
                if old < people <= value:
                    if best is not None and i >= best:
                        continue
                    # Every newly feasible window must contain i.
                    found = _first(capacity, max(start, i - length + 1),
                                   min(stop, i + length), people, length)
                    if found is None:
                        continue
                elif value < people <= old:
                    if best is None or not best <= i < best + length:
                        continue
                    # Earlier starts were impossible or now include the hole.
                    found = _first(capacity, i + 1, stop, people, length)
                    end = stop if found is None else found + length
                    if end > watched[j]:
                        for pos in range(watched[j], end):
                            interested[pos].append(j)
                        watched[j] = end
                else:
                    continue
                answers[j] = found
                dirty = True
            if dirty:
                frame = tuple(answers)
        frames.append(frame)
    return tuple(frames), tuple(capacity)
