"""Online filtering by rotating filter stages and bounding dense spatial queries."""


def _route(kind, rows, ids, stages, accepted):
    # Each ID has already passed every stage to the left of this suffix.
    if kind == "machines":
        for i in ids:
            row = rows[i]
            for col, mask, out in stages:
                if row[col] & mask:
                    out.append(i)
                    break
            else:
                accepted.append(i)
    elif kind == "exclude":
        for i in ids:
            line = rows[i]
            for _, phrase, out in stages:
                if line.find(phrase) >= 0:
                    out.append(i)
                    break
            else:
                accepted.append(i)
    else:
        for i in ids:
            x, y = rows[i]
            for _, (a, b, limit), out in stages:
                dx, dy = x - a, y - b
                if dx * dx + dy * dy > limit:
                    out.append(i)
                    break
            else:
                accepted.append(i)


def _pipeline(kind, rows, initial, edits):
    stages = [(k, value, []) for k, value in enumerate(initial)]
    by_column = stages.copy()
    passed = []
    _route(kind, rows, range(len(rows)), stages, passed)
    frame = bytearray(len(rows))
    for i in passed:
        frame[i] = 1
    result = [bytes(frame)]

    for k, value in edits:
        previous = by_column[k]
        if previous[1] == value:
            result.append(result[-1])
            continue

        # Moving one stage to the end preserves every other first failure.
        # The old rejects need only traverse the stages that followed it.
        released = previous[2]
        if previous is stages[-1]:
            passed.extend(released)
            stages.pop()
        else:
            slot = stages.index(previous)
            del stages[slot]
            if released:
                _route(kind, rows, released, stages[slot:], passed)
        rejected = []
        stage = (k, value, rejected)
        by_column[k] = stage
        stages.append(stage)

        # Partition the input to the final stage while producing the frame.
        winners = []
        if kind == "machines":
            for i in passed:
                if rows[i][k] & value:
                    rejected.append(i)
                    frame[i] = 0
                else:
                    winners.append(i)
                    frame[i] = 1
        elif kind == "exclude":
            for i in passed:
                if rows[i].find(value) >= 0:
                    rejected.append(i)
                    frame[i] = 0
                else:
                    winners.append(i)
                    frame[i] = 1
        else:
            a, b, limit = value
            for i in passed:
                x, y = rows[i]
                dx, dy = x - a, y - b
                if dx * dx + dy * dy > limit:
                    rejected.append(i)
                    frame[i] = 0
                else:
                    winners.append(i)
                    frame[i] = 1
        passed = winners
        result.append(bytes(frame))
    return tuple(result)


def _covers(box, circle):
    left, right, bottom, top = box
    a, b, limit = circle
    dx = max(a - left, right - a)
    dy = max(b - bottom, top - b)
    return dx * dx + dy * dy <= limit


def _outside(rows, circle):
    a, b, limit = circle
    mask = bytearray(len(rows))
    for i, (x, y) in enumerate(rows):
        dx, dy = x - a, y - b
        if dx * dx + dy * dy > limit:
            mask[i] = 1
    return int.from_bytes(mask, "little")


def _intersect(masks, all_rows, n):
    denied = 0
    for mask in masks:
        denied |= mask
    return (all_rows ^ denied).to_bytes(n, "little")


def competitor(payload):
    kind, rows, initial, edits = payload
    if kind == "delivery" and initial and rows:
        xs, ys = zip(*rows)
        box = min(xs), max(xs), min(ys), max(ys)
        full = [_covers(box, circle) for circle in initial]
        if sum(full) * 2 >= len(full):
            # Dense regime. A covering disk costs one farthest-corner test.
            n = len(rows)
            all_rows = int.from_bytes(b"\x01" * n, "little")
            masks = [0 if inside else _outside(rows, rule)
                     for inside, rule in zip(full, initial)]
            answer = _intersect(masks, all_rows, n)
            result = [answer]
            for k, rule in edits:
                new = 0 if _covers(box, rule) else _outside(rows, rule)
                if masks[k] != new:
                    masks[k] = new
                    answer = _intersect(masks, all_rows, n)
                result.append(answer)
            return tuple(result)
    return _pipeline(kind, rows, initial, edits)
