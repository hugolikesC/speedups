"""Online all-of queries over fixed rows and one changing condition."""

from bisect import bisect_right
from itertools import accumulate


def _box(points):
    xs, ys = zip(*points)
    return min(xs), max(xs), min(ys), max(ys)


def _covers(box, circle):
    left, right, bottom, top = box
    a, b, limit = circle
    dx = max(a - left, right - a)
    dy = max(b - bottom, top - b)
    return dx * dx + dy * dy <= limit


def _route(kind, rows, ids, stages, start):
    """Send each released row through only the suffix it has yet to pass."""
    passed = []
    end = len(stages)
    if kind == "machines":
        for i in ids:
            row = rows[i]
            j = start
            while j != end:
                mask, rejected, nxt = stages[j]
                if row[j] & mask:
                    rejected.append(i)
                    break
                j = nxt
            else:
                passed.append(i)
    elif kind == "exclude":
        for i in ids:
            line = rows[i]
            j = start
            while j != end:
                phrase, rejected, nxt = stages[j]
                if line.find(phrase) >= 0:
                    rejected.append(i)
                    break
                j = nxt
            else:
                passed.append(i)
    else:
        for i in ids:
            x, y = rows[i]
            j = start
            while j != end:
                (a, b, limit), rejected, nxt = stages[j]
                dx, dy = x - a, y - b
                if dx * dx + dy * dy > limit:
                    rejected.append(i)
                    break
                j = nxt
            else:
                passed.append(i)
    return passed


def _packed_losses(packed, ends, ids, phrase, rows):
    # The search can cross a line boundary. If it does, no later start in
    # the same line can fit either. Skip that line, not the whole hit.
    if not phrase:
        return ids.copy()
    losses = []
    size = len(phrase)
    start = 0
    first = 0
    # Keep even a string matching every line to linear index work.
    for _ in range(len(ids) // len(ids).bit_length()):
        pos = packed.find(phrase, start)
        if pos < 0:
            return losses
        j = bisect_right(ends, pos, first)
        start = ends[j]
        if pos + size <= start:
            losses.append(ids[j])
        first = j + 1
        if first == len(ids):
            return losses
    for j in range(first, len(ids)):
        i = ids[j]
        if rows[i].find(phrase) >= 0:
            losses.append(i)
    return losses


def _sparse(kind, rows, initial, edits):
    # Intrusive order by integer index. The end sentinel records the tail.
    end = len(initial)
    stages = [[rule, [], k + 1] for k, rule in enumerate(initial)]
    prev = list(range(-1, end))
    candidates = _route(kind, rows, range(len(rows)), stages, 0)
    flags = bytearray(len(rows))
    for i in candidates:
        flags[i] = 1
    frames = [bytes(flags)]
    current = None
    losses = []
    summary = None

    for k, value in edits:
        stage = stages[k]
        old = stage[0]
        if value == old:
            frames.append(frames[-1])
            continue

        if k != current:
            # Commit the previous cut just once, on leaving its edit run.
            if current is not None:
                stages[current][1] = losses
                if losses:
                    candidates = [i for i in candidates if flags[i]]
            summary = None
            current = k
            released, nxt = stage[1], stage[2]
            if nxt != end:
                if released:
                    released = _route(kind, rows, released, stages, nxt)
                # Move k to the end. No search or shift of unrelated rules.
                p = prev[k]
                if p >= 0:
                    stages[p][2] = nxt
                prev[nxt] = p
                tail = prev[end]
                stages[tail][2] = k
                prev[k], prev[end] = tail, k
                stage[2] = end
            stage[1] = None
            candidates.extend(released)
            # Previous winners followed by newly exposed (still off) rows.
            losses = released
        elif summary is None and len(candidates) > 1:
            # Only a second distinct setting pays to index this fixed input.
            if kind == "machines":
                summary = 0
                for i in candidates:
                    summary |= rows[i][k]
            elif kind == "exclude":
                lines = [rows[i] for i in candidates]
                summary = b"".join(lines), list(accumulate(map(len, lines)))
            else:
                summary = _box(rows[i] for i in candidates)

        stage[0] = value
        if not candidates:
            frames.append(frames[-1])
            continue
        if kind == "machines":
            if summary is not None and not ((old ^ value) & summary):
                frames.append(frames[-1])
                continue
            if summary is not None and not (summary & value):
                denied = []
            else:
                denied = [i for i in candidates if rows[i][k] & value]
        elif kind == "exclude":
            if summary is None:
                denied = [i for i in candidates if rows[i].find(value) >= 0]
            else:
                denied = _packed_losses(*summary, candidates, value, rows)
        else:
            if summary is not None and _covers(summary, value):
                denied = []
            else:
                a, b, limit = value
                denied = []
                for i in candidates:
                    x, y = rows[i]
                    dx, dy = x - a, y - b
                    if dx * dx + dy * dy > limit:
                        denied.append(i)

        if denied == losses:
            frames.append(frames[-1])
        else:
            for i in losses:
                flags[i] = 1
            for i in denied:
                flags[i] = 0
            frames.append(bytes(flags))
            losses = denied
    return tuple(frames)


def _tiles(rows, box):
    left, right, bottom, top = box
    mx, my = (left + right) // 2, (bottom + top) // 2
    groups = [[], [], [], []]
    for i, (x, y) in enumerate(rows):
        groups[(x > mx) + 2 * (y > my)].append((i, x, y))
    return [(bounds, group) for bounds, group in zip(
        ((left, mx, bottom, my), (mx+1, right, bottom, my),
         (left, mx, my+1, top), (mx+1, right, my+1, top)), groups) if group]


def _partial(tiles, circle):
    a, b, limit = circle
    denied = []
    for bounds, group in tiles:
        if _covers(bounds, circle):
            continue
        for i, x, y in group:
            dx, dy = x - a, y - b
            if dx * dx + dy * dy > limit:
                denied.append(i)
    return denied


def _dense(rows, initial, edits, box, covered):
    # Maintain multiplicities of sparse exceptions to nearly universal rules.
    rules = list(initial)
    tiles = None
    blocked = []
    counts = [0] * len(rows)
    flags = bytearray(b"\x01") * len(rows)
    total = 0
    for rule, full in zip(initial, covered):
        if full:
            blocked.append(())
            continue
        if tiles is None:
            tiles = _tiles(rows, box)
        denied = _partial(tiles, rule)
        total += len(denied)
        if total > len(rows):
            return _sparse("delivery", rows, initial, edits)
        for i in denied:
            counts[i] += 1
            flags[i] = 0
        blocked.append(denied)
    frames = [bytes(flags)]
    stream = iter(edits)
    for k, rule in stream:
        if rules[k] == rule:
            frames.append(frames[-1])
            continue
        rules[k] = rule
        if _covers(box, rule):
            denied = ()
        else:
            if tiles is None:
                tiles = _tiles(rows, box)
            denied = _partial(tiles, rule)

        # Add first. Rows in both versions never cross zero in between.
        changed = False
        for i in denied:
            if not counts[i]:
                flags[i] = 0
                changed = True
            counts[i] += 1
        for i in blocked[k]:
            counts[i] -= 1
            if not counts[i]:
                flags[i] = 1
                changed = True
        total += len(denied) - len(blocked[k])
        blocked[k] = denied
        frames.append(bytes(flags) if changed else frames[-1])
        if total > len(rows):
            # Convert at most once. The new initial frame duplicates this one.
            suffix = _sparse("delivery", rows, rules, stream)
            frames.extend(suffix[1:])
            break
    return tuple(frames)


def improved(payload):
    kind, rows, initial, edits = payload
    if not rows or not initial:
        return (b"\x01" * len(rows),) * (1 + len(edits))
    if kind == "delivery":
        box = _box(rows)
        covered = [_covers(box, rule) for rule in initial]
        if 2 * sum(covered) >= len(initial):
            return _dense(rows, initial, edits, box, covered)
    return _sparse(kind, rows, initial, edits)
