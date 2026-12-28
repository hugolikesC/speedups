"""First crossings with a translated prefix maximum and bounded repairs."""

from bisect import bisect_left
from itertools import chain


def _height(text):
    return (len(text) + 63) // 64 or 1


def _measure(line, i, patch):
    # Each tab adds at most three bytes. A line whose upper and lower
    # lengths fit in the same fragment count can retain its original bytes.
    size = len(line)
    if size <= 16:
        return 1
    low = (size + 63) // 64
    if size + 3 * line.count(b"\t") <= 64 * low:
        return low
    patch[i] = text = line.expandtabs(4)
    return _height(text)


def _fragment(initial, patch, shown, i, part):
    text = shown.get(i)
    if text is None:
        text = patch.get(i, initial[i])
        if 9 in text:
            text = patch[i] = text.expandtabs(4)
        shown[i] = text
    return i, part, text[64*part:64*(part+1)]


def _join(left, right):
    # Maximum over nonempty prefixes, then change carried to the next block.
    return max(left[0], left[1] + right[0]), left[1] + right[1]


def _blocks(kind, initial, patch, events, answers):
    """Exact fallback. Level h contains every complete aligned 2**h block."""
    wrap = kind == "wrap"
    host = kind == "host"
    levels = [[]]
    for event in events:
        if type(event) is tuple:
            i, row = event
            if wrap and i < len(levels[0]) and 9 in row:
                row = row.expandtabs(4)
            patch[i] = row
            if i >= len(levels[0]):
                continue
            value = _height(row) if wrap else row[1] - row[2]
            node = value, 0 if host else value
            for level in levels:
                if i >= len(level) or level[i] == node:
                    break
                level[i] = node
                if (i | 1) >= len(level):
                    break
                i >>= 1
                node = _join(level[2*i], level[2*i + 1])
            continue

        # Skip the longest prefix in which every score is below the target.
        i, need = 0, event
        for h in range(len(levels) - 1, -1, -1):
            level = levels[h]
            j = i >> h
            if j < len(level) and level[j][0] < need:
                need -= level[j][1]
                i += 1 << h

        if i < len(levels[0]):
            value = levels[0][i][0]
            row = patch.get(i, initial[i])
        else:
            # Complete pairs as rows arrive. Fewer than two nodes per row
            # on average, and even the first search stops at its answer.
            for i in range(i, len(initial)):
                row = patch.get(i, initial[i])
                if wrap:
                    if 9 in row:
                        row = patch[i] = row.expandtabs(4)
                    value = _height(row)
                else:
                    value = row[1] - row[2]
                node = value, 0 if host else value
                h = 0
                while True:
                    level = levels[h]
                    level.append(node)
                    if len(level) & 1:
                        break
                    node = _join(level[-2], node)
                    h += 1
                    if h == len(levels):
                        levels.append([])
                if value >= need:
                    break
                need -= 0 if host else value
            else:
                answers.append(None)
                continue
        if wrap:
            part = need - 1
            answers.append((i, part, row[64*part:64*(part+1)]))
        elif host:
            answers.append((i, row[0], value - need))
        else:
            answers.append((i, row[0], event - need + value))
    return tuple(answers)


def _cumulative(kind, initial, events):
    wrap = kind == "wrap"
    n = len(initial)
    heights, shown = [], {}
    patch, peaks, answers = {}, [], []
    # Relative to the frozen guide, the front has offset 'front' and the
    # tail has offset 'tail'. Only rows in [left, right) can be in between.
    left, right = n, 0
    front = tail = total = spent = 0
    ceiling = None
    stream = iter(events)
    for event in stream:
        if type(event) is tuple:
            i, row = event
            if i >= len(peaks):
                patch[i] = row
                continue
            if wrap:
                shown.pop(i, None)
                patch[i] = row
                height = _measure(row, i, patch)
                change = height - heights[i]
                heights[i] = height
            else:
                old = patch.get(i, initial[i])
                change = (row[1] - row[2]) - (old[1] - old[2])
                patch[i] = row
            if not change:
                continue
            if i < left:
                left = i
            if i > right:
                # Include the portion of the old uniform tail before i.
                bound = peaks[i-1] + tail
                if ceiling is None or bound > ceiling:
                    ceiling = bound
                right = i
            elif i < right and (change > 0 or i == 0):
                ceiling += change
            tail += change
            continue

        need = event - tail
        if right and (event <= ceiling or need <= peaks[right-1]):
            if left and event <= peaks[left-1] + front:
                need = event - front
            elif wrap and event > peaks[right] + tail - heights[right]:
                # Positive heights tell us the exact start of the last edit.
                if need <= peaks[right]:
                    part = heights[right] - 1 + need - peaks[right]
                    answers.append(_fragment(initial, patch, shown, right, part))
                    continue
            else:
                # An earlier winner might be hidden by an old maximum.
                # Re-anchor only until the two running maxima meet.
                if spent >= len(peaks):
                    del peaks, heights, shown
                    return _blocks(kind, initial, patch,
                                   chain((event,), stream), answers)
                score = -tail
                for i, old_peak in enumerate(peaks):
                    if wrap:
                        score += heights[i]
                    else:
                        row = patch.get(i, initial[i])
                        score += row[1] - row[2]
                    if i == 0 or score > best:
                        best = score
                    peaks[i] = best
                    if i + 1 >= right and best == old_peak:
                        break
                spent += i + 1
                front = tail
                left, right, ceiling = n, 0, None

        if peaks and peaks[-1] >= need:
            i = bisect_left(peaks, need)
        elif len(peaks) == n:
            answers.append(None)
            continue
        else:
            best = peaks[-1] if peaks else None
            for i in range(len(peaks), n):
                row = patch.get(i, initial[i])
                if wrap:
                    height = _measure(row, i, patch)
                    heights.append(height)
                    total += height
                    best = total
                else:
                    total += row[1] - row[2]
                    if best is None or total > best:
                        best = total
                peaks.append(best)
                if total >= need:
                    break
            else:
                answers.append(None)
                continue

        if wrap:
            part = heights[i] - 1 + need - peaks[i]
            answers.append(_fragment(initial, patch, shown, i, part))
        else:
            row = patch.get(i, initial[i])
            answers.append((i, row[0], event - need + peaks[i]))
    return tuple(answers)


def _independent(initial, events):
    # The frozen guide can overestimate after a decrease. Track only the
    # first possible exception to its upper bounds and the largest excess row.
    patch, peaks, answers = {}, [], []
    n = first = len(initial)
    raised = None
    spent = 0
    stream = iter(events)
    for event in stream:
        if type(event) is tuple:
            i, row = event
            patch[i] = row
            if i < len(peaks):
                value = row[1] - row[2]
                if value > peaks[i]:
                    if i < first:
                        first = i
                    if raised is None or value > raised:
                        raised = value
            continue

        i = bisect_left(peaks, event) if peaks and peaks[-1] >= event else len(peaks)
        if first < i and raised >= event:
            i = first
        if i == n:
            answers.append(None)
            continue
        if i < len(peaks):
            row = patch.get(i, initial[i])
            free = row[1] - row[2]
            if free >= event:
                answers.append((i, row[0], free - event))
                continue
            # All earlier rows are too small, even with outstanding raises.
            spent += len(peaks) - i
            if spent > len(peaks):
                del peaks
                return _blocks("host", initial, patch,
                               chain((event,), stream), answers)
            del peaks[i:]
            if first >= i:
                first, raised = n, None

        best = peaks[-1] if peaks else None
        for i in range(len(peaks), n):
            row = patch.get(i, initial[i])
            free = row[1] - row[2]
            if best is None or free > best:
                best = free
            peaks.append(best)
            if free >= event:
                answers.append((i, row[0], free - event))
                break
        else:
            answers.append(None)
    return tuple(answers)


def improved(payload):
    kind, initial, events = payload
    if kind == "host":
        return _independent(initial, events)
    if kind in ("stock", "wrap"):
        return _cumulative(kind, initial, events)
    raise ValueError(kind)
