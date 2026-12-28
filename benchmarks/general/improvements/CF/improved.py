"""Classify conditional transitions over a batch before maintaining answers."""

from bisect import bisect_left
from operator import itemgetter


def _tree(parts, join, identity):
    """Maintain unresolved summaries in order, with early termination."""
    base = 1 << (len(parts) - 1).bit_length()
    nodes = [identity] * (2 * base)
    nodes[base:base + len(parts)] = parts
    for p in range(base - 1, 0, -1):
        nodes[p] = join(nodes[2 * p], nodes[2 * p + 1])

    def change(index, value):
        p = base + index
        while nodes[p] != value:
            nodes[p] = value
            p >>= 1
            if not p:
                break
            value = join(nodes[2 * p], nodes[2 * p + 1])
        return nodes[1]

    return nodes[1], change


def _finish(rows):
    t = 0
    for r, d in rows:
        if r > t:
            t = r
        t += d
    return t


def _halves(initial, edits):
    # Avoid building envelopes for a short queue. The right half acts on
    # an incoming finish t as max(t + work, finish_from_zero).
    mid = len(initial) // 2
    a, b = list(initial[:mid]), list(initial[mid:])
    work = sum(map(itemgetter(1), b))
    first, second = _finish(a), _finish(b)
    answers = [max(first + work, second)]
    for i, row in edits:
        if i < mid:
            if a[i] != row:
                a[i] = row
                first = _finish(a)
        else:
            j = i - mid
            if b[j] != row:
                work += row[1] - b[j][1]
                b[j] = row
                second = _finish(b)
        end = first + work
        answers.append(end if end > second else second)
    return tuple(answers)


def _chain(a, b):
    end = a[0] + b[1]
    return (end if end > b[0] else b[0]), a[1] + b[1]


def _jobs(initial, edits):
    if not edits:
        return (_finish(initial),)
    n = len(initial)
    if n <= 48:
        return _halves(initial, edits)
    ready = list(map(itemgetter(0), initial))
    duration = list(map(itemgetter(1), initial))
    early, late = ready.copy(), ready.copy()
    short, long = duration.copy(), duration.copy()
    for i, (r, d) in edits:
        if r < early[i]:
            early[i] = r
        elif r > late[i]:
            late[i] = r
        if d < short[i]:
            short[i] = d
        elif d > long[i]:
            long[i] = d

    # Bound every reachable incoming time. A compulsory wait discards
    # the prefix. An impossible wait contributes only to the group's work.
    low = high = 0
    owner = [0] * n
    heads, work = [], []
    for i in range(n):
        if early[i] >= high:
            heads.clear()
            work.clear()
        if not heads or late[i] > low:
            heads.append(i)
            work.append(duration[i])
        else:
            work[-1] += duration[i]
        owner[i] = len(heads) - 1
        low = (early[i] if early[i] > low else low) + short[i]
        high = (late[i] if late[i] > high else high) + long[i]

    # Factor out the final group's work. It shifts the answer uniformly.
    first = heads[0]
    last = len(heads) - 1
    tail = work[last]
    work[last] = 0
    parts = [(ready[i] + w, w) for i, w in zip(heads, work)]
    root, change = _tree(parts, _chain, (0, 0))
    answers = [root[0] + tail]
    for i, (r, d) in edits:
        if i >= first:
            g = owner[i]
            delta = d - duration[i]
            duration[i] = d
            if g == last:
                tail += delta
                delta = 0
            h = heads[g]
            if delta or (i == h and ready[h] != r):
                if i == h:
                    ready[h] = r
                work[g] += delta
                root = change(g, (ready[h] + work[g], work[g]))
        answers.append(root[0] + tail)
    return tuple(answers)


def _drop(values):
    peak = best = 0
    for x in values:
        if x > peak:
            peak = x
        elif peak - x > best:
            best = peak - x
    return best


def _compact(tag, initial, edits):
    """Fold long immutable runs into equivalent records before classifying."""
    live = set(map(itemgetter(0), edits))
    # Require a threefold reduction even at three records per frozen run.
    if 3 * (4 * len(live) + 3) > len(initial):
        return initial, edits
    rows = []
    slots = {}
    start = 0
    for i in sorted(live) + [len(initial)]:
        if i > start:
            frozen = initial[start:i]
            if tag == "jobs":
                work = sum(map(itemgetter(1), frozen))
                rows.append((_finish(frozen) - work, work))
            elif tag == "text":
                rows.append(b''.join(frozen))
            else:
                low, peak = min(frozen), max(frozen)
                # Same low, high and fall. The last point is never below low.
                rows.extend((low, peak, peak - _drop(frozen)))
        if i < len(initial):
            slots[i] = len(rows)
            rows.append(initial[i])
            start = i + 1
    return rows, tuple((slots[i], x) for i, x in edits)


def _cross(a, b):
    return max(a[0], b[0], a[1] - b[2]), max(a[1], b[1]), min(a[2], b[2])


def _tank(initial, edits):
    if not edits:
        return (_drop(initial),)
    lo, hi = list(initial), list(initial)
    for i, x in edits:
        if x < lo[i]:
            lo[i] = x
        elif x > hi[i]:
            hi[i] = x

    # At a certain new peak, all earlier peaks can be forgotten. Also
    # bound the overall score from below and each section's score from above.
    sections = []
    guaranteed = possible = floor = bound = start = 0
    for i, (a, b) in enumerate(zip(lo, hi)):
        if a >= possible:
            if bound:
                sections.append((start, i, bound))
            start, bound = i, 0
        elif possible - a > bound:
            bound = possible - a
        if guaranteed - b > floor:
            floor = guaranteed - b
        if b > possible:
            possible = b
        if a > guaranteed:
            guaranteed = a
    sections.append((start, len(initial), bound))

    scores = [floor]
    areas = [None] * len(initial)
    for left, right, upper in sections:
        if upper <= floor:
            continue
        values = list(initial[left:right])
        repair = None
        if len(values) <= 48:
            score = _drop(values)
        else:
            root, repair = _tree([(0, x, x) for x in values], _cross, (0, 0, 1 << 32))
            score = root[0]
        area = (len(scores), left, values, repair)
        areas[left:right] = [area] * (right - left)
        scores.append(score)
    if len(scores) == 1:
        return (floor,) * (len(edits) + 1)
    maintain = None
    if len(scores) > 128:
        best, maintain = _tree(scores, max, 0)
    else:
        best = max(scores)
    answers = [best]
    for i, x in edits:
        area = areas[i]
        if area is not None:
            g, left, values, repair = area
            j = i - left
            if values[j] != x:
                values[j] = x
                now = _drop(values) if repair is None else repair(j, (0, x, x))[0]
                old = scores[g]
                if now != old:
                    scores[g] = now
                    if maintain is not None:
                        best = maintain(g, now)
                    elif now > best:
                        best = now
                    elif old == best:
                        best = max(scores)
        answers.append(best)
    return tuple(answers)


def _lines(part):
    """Longest line, first and last widths, absence of LF."""
    lines = part.split(b'\n')
    return max(map(len, lines)), len(lines[0]), len(lines[-1]), len(lines) == 1


def _splice(a, b):
    return (max(a[0], b[0], a[2] + b[1]),
            a[1] + b[1] if a[3] else a[1],
            a[2] + b[2] if b[3] else b[2],
            a[3] and b[3])


def _flat(gaps, sites):
    # Only possible separators have slots. Collect adjacent gaps while
    # such a slot is inactive, recording which line each gap now belongs to.
    lines, owner = [], []
    width = inside = 0
    for i, (peak, head, tail, whole) in enumerate(sites):
        owner.append(len(lines))
        width += gaps[i] + head
        if not whole:
            lines.append(width)
            width = tail
            if peak > inside:
                inside = peak
    owner.append(len(lines))
    lines.extend((width + gaps[-1], inside))
    return lines, owner


def _text(initial, edits):
    if not edits:
        return (max(map(len, b''.join(initial).split(b'\n'))),)
    cuts = {i for i, text in enumerate(initial) if 10 in text}
    cuts.update(i for i, text in edits if 10 in text)
    cuts = sorted(cuts)
    gaps = []
    start = 0
    for i in cuts:
        gaps.append(sum(map(len, initial[start:i])))
        start = i + 1
    gaps.append(sum(map(len, initial[start:])))
    sites = [_lines(initial[i]) for i in cuts]
    rows = list(initial)
    if len(cuts) <= 64:
        lines, owner = _flat(gaps, sites)
        best = max(lines)
        answers = [best]
        for i, text in edits:
            old = rows[i]
            if old == text:
                answers.append(best)
                continue
            rows[i] = text
            g = bisect_left(cuts, i)
            if g < len(cuts) and cuts[g] == i:
                sites[g] = _lines(text)
                lines, owner = _flat(gaps, sites)
                best = max(lines)
            else:
                delta = len(text) - len(old)
                if delta:
                    gaps[g] += delta
                    p = owner[g]
                    prior = lines[p]
                    lines[p] = prior + delta
                    if lines[p] > best:
                        best = lines[p]
                    elif prior == best:
                        best = max(lines)
            answers.append(best)
        return tuple(answers)

    # Many possible cuts. A leaf contains a permanent gap and the next
    # site. No old fragment needs scanning when only the gap changes.
    empty = (0, 0, 0, True)
    sites.append(empty)

    def leaf(g):
        w = gaps[g]
        return _splice((w, w, w, True), sites[g])

    root, change = _tree([leaf(j) for j in range(len(gaps))], _splice, empty)
    answers = [root[0]]
    for i, text in edits:
        old = rows[i]
        if old == text:
            answers.append(root[0])
            continue
        rows[i] = text
        g = bisect_left(cuts, i)
        if g < len(cuts) and cuts[g] == i:
            sites[g] = _lines(text)
        else:
            gaps[g] += len(text) - len(old)
        root = change(g, leaf(g))
        answers.append(root[0])
    return tuple(answers)


def improved(payload):
    tag, initial, edits = payload
    if edits and len(initial) > 48:
        initial, edits = _compact(tag, initial, edits)
    if tag == "jobs":
        return _jobs(initial, edits)
    if tag == "text":
        return _text(initial, edits)
    if tag == "tank":
        return _tank(initial, edits)
    raise ValueError(tag)
