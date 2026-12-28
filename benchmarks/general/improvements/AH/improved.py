"""Maintain sufficient information to prove which display answers can change."""

from bisect import bisect_left


def improved(payload):
    kind, initial, rows, edits = payload
    cells = list(initial)
    if kind == "booking":
        return _bookings(cells, rows, edits)
    if kind == "caption":
        return _captions(cells, rows, edits)
    if kind == "parcel":
        return _parcels(cells, rows, edits)
    raise ValueError("Unknown display")


def _seek(cells, watch, j, left, stop, people, length):
    """Certify a range of possible starts with blockers and a first winner."""
    width = length
    if type(length) is not int:
        if length > stop - left or length != int(length):
            return None
        width = int(length)
    known = left
    end = left + width
    while end <= stop:
        # [end - length, known) already passed the capacity test.
        i = end - 1
        while i >= known and cells[i] >= people:
            i -= 1
        if i < known:
            for slot in range(end - width, end):
                watch[slot].add(j)
            return end - length
        # A failure at i rules out every remaining start through i.
        watch[i].add(j)
        known = end
        end = i + 1 + width
    return None


def _bookings(cells, rows, edits):
    watch = [set() for _ in cells]
    answers = []
    for j, (start, stop, people, length) in enumerate(rows):
        answers.append(_seek(cells, watch, j, start, stop, people, length))
    frame = tuple(answers)
    frames = [frame]
    for i, value in edits:
        old = cells[i]
        if old != value:
            cells[i] = value
            dirty = False
            for j in watch[i]:
                start, stop, people, length = rows[j]
                winner = answers[j]
                if old < people <= value:
                    if winner is not None and winner <= i:
                        continue
                    # Repair just the windows that lost a possible blocker.
                    width = int(length)
                    left = max(start, i - width + 1)
                    right = min(stop, i + width)
                    answer = _seek(cells, watch, j, left, right, people, length)
                    if answer is None:
                        continue
                elif value < people <= old:
                    if winner is None or i < winner or i >= winner + length:
                        continue
                    # The new blocker at i is already being watched.
                    answer = _seek(cells, watch, j, i + 1, stop, people, length)
                else:
                    continue
                dirty = True
                answers[j] = answer
            if dirty:
                frame = tuple(answers)
        frames.append(frame)
    return tuple(frames), tuple(cells)


def _layout(cells, row):
    limit, words = row
    used = 0
    cuts = []
    for p, word in enumerate(words):
        width = cells[word]
        if used and used + 1 + width > limit:
            cuts.append(p)
            used = width
        else:
            used += width + (used != 0)
    return tuple(cuts), used


def _patch(cells, rows, affected, answers, delta, upper=None, span=0):
    """Use a matching interval or a local last-line proof before rescanning."""
    for j, first, copies in affected:
        cuts, used = answers[j]
        if upper is not None and cuts == upper[j][0]:
            difference = upper[j][1] - used
            if difference:
                answers[j] = cuts, used + (difference // span) * delta
            continue
        if delta is not None:
            start = cuts[-1] if cuts else 0
            # A smaller leading word might fit on the previous line.
            if first > start or (first == start and (not start or delta > 0)):
                limit, words = rows[j]
                final = used + copies * delta
                if final <= limit or start == len(words) - 1:
                    answers[j] = cuts, final
                    continue
        answers[j] = _layout(cells, rows[j])


def _captions(cells, rows, edits):
    # Fuse first layout and static reverse indexing. Consecutive insertions
    # to any one bucket by the same row represent a single dependency.
    uses = [[] for _ in cells]
    answers = []
    for j, (limit, words) in enumerate(rows):
        used = 0
        cuts = []
        for p, word in enumerate(words):
            bucket = uses[word]
            if not bucket or bucket[-1][0] != j:
                bucket.append((j, p, 1))
            else:
                _, first, copies = bucket[-1]
                bucket[-1] = (j, first, copies + 1)
            width = cells[word]
            if used and used + 1 + width > limit:
                cuts.append(p)
                used = width
            else:
                used += width + (used != 0)
        answers.append((tuple(cuts), used))

    frame = tuple(answers)
    frames = [frame]
    active = None
    integral = all(type(w) is int for w in cells)
    for word, value in edits:
        old = cells[word]
        if old == value:
            frames.append(frame)
            continue
        cells[word] = value
        affected = uses[word]
        if not affected:
            frames.append(frame)
            continue
        if type(value) is not int:
            integral = False
        if active != word or not integral:
            # Defer the frame index until a second change of this coordinate.
            active = word
            previous = old, frame
            variants = None
        else:
            if variants is None:
                first, base = previous
                variants = {first: base, old: frame}
                anchors = sorted(variants)
            hit = variants.get(value)
            if hit is not None:
                frame = hit
                answers = None
                frames.append(frame)
                continue
            pivot = bisect_left(anchors, value)

        if variants is not None and 0 < pivot < len(anchors):
            lo, hi = anchors[pivot - 1], anchors[pivot]
            a, b = variants[lo], variants[hi]
            if a == b:
                frame = a
                answers = None
            else:
                answers = list(a)
                _patch(cells, rows, affected, answers, value - lo, b, hi - lo)
                frame = tuple(answers)
        else:
            if answers is None:
                answers = list(frame)
            delta = value - old if integral else None
            _patch(cells, rows, affected, answers, delta)
            frame = tuple(answers)

        if variants is not None:
            variants[value] = frame
            # Bound reference movement on insertion. Keep all exact hits,
            # thinning only the interpolation witnesses.
            if len(anchors) >= len(rows) + 2:
                anchors = [anchors[0], anchors[-1]]
                pivot = bisect_left(anchors, value)
            anchors.insert(pivot, value)
        frames.append(frame)
    return tuple(frames), tuple(cells)


def _arrival(cells, start, t):
    while start != -1:
        start, opening, duration = cells[start]
        if t < opening:
            t = opening
        t += duration
    return t


def _compose(cell, suffixes):
    nxt, opening, duration = cell
    if nxt == -1:
        return duration, opening + duration
    travel, floor = suffixes[nxt]
    travel += duration
    minimum = opening + travel
    return travel, minimum if minimum > floor else floor


def _activate(i, cells, parents, suffixes):
    # Stop on reaching a suffix that another reachable path already built.
    path = []
    while i != -1 and suffixes[i] is None:
        path.append(i)
        nxt = cells[i][0]
        if nxt != -1:
            parents[nxt].add(i)
        i = nxt
    for u in reversed(path):
        suffixes[u] = _compose(cells[u], suffixes)


def _parcels(cells, rows, edits):
    # Only integer addition can safely be reassociated here. Keep the
    # literal evaluation order for nonintegral times, even after an edit.
    exact = (all(type(t) is int for _, t in rows) and
             all(type(o) is int and type(d) is int for _, o, d in cells))
    if exact:
        parents = [set() for _ in cells]
        starts = [[] for _ in cells]
        suffixes = [None] * len(cells)
        times = []
        for j, (i, t) in enumerate(rows):
            if i != -1:
                starts[i].append(j)
                if suffixes[i] is None:
                    _activate(i, cells, parents, suffixes)
                travel, floor = suffixes[i]
                t += travel
                if t < floor:
                    t = floor
            times.append(t)
        frame = tuple(times)
    else:
        frame = tuple(_arrival(cells, u, t) for u, t in rows)
    frames = [frame]

    for i, value in edits:
        old = cells[i]
        if value != old:
            cells[i] = value
            if not exact or type(value[1]) is not int or type(value[2]) is not int:
                exact = False
                frame = tuple(_arrival(cells, u, t) for u, t in rows)
            elif suffixes[i] is not None:
                before, after = old[0], value[0]
                if before != after:
                    # Attach first so a shared tail survives the detach.
                    if after != -1:
                        if suffixes[after] is None:
                            _activate(after, cells, parents, suffixes)
                        parents[after].add(i)
                    if before != -1:
                        parents[before].remove(i)
                        while before != -1 and not starts[before] and not parents[before]:
                            suffixes[before] = None
                            nxt = cells[before][0]
                            if nxt != -1:
                                parents[nxt].remove(before)
                            before = nxt

                dirty = False
                todo = [i]
                while todo:
                    u = todo.pop()
                    summary = _compose(cells[u], suffixes)
                    if suffixes[u] == summary:
                        continue
                    suffixes[u] = summary
                    travel, floor = summary
                    for j in starts[u]:
                        t = rows[j][1] + travel
                        if t < floor:
                            t = floor
                        if times[j] != t:
                            times[j] = t
                            dirty = True
                    todo.extend(parents[u])
                if dirty:
                    frame = tuple(times)
        frames.append(frame)
    return tuple(frames), tuple(cells)
