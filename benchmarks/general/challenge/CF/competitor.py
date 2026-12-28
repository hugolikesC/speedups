"""Point updates for ordered schedules, byte lines and level histories."""

from bisect import bisect_left, bisect_right
from math import isqrt


def _end(queue):
    t = 0
    for release, duration in queue:
        if t < release:
            t = release
        t += duration
    return t


def _collapse(queue):
    # A whole queue behaves exactly like a single job with this release.
    work = end = 0
    for release, duration in queue:
        if release > end:
            end = release
        end += duration
        work += duration
    return end - work, work


def _jobs(initial, edits):
    rows = list(initial)
    n = len(rows)
    if n <= 32:
        answers = [_end(rows)]
        for i, job in edits:
            if rows[i] == job:
                answers.append(answers[-1])
            else:
                rows[i] = job
                answers.append(_end(rows))
        return tuple(answers)

    width = round(n ** (1 / 3))
    chunks = [_collapse(rows[p:p + width]) for p in range(0, n, width)]
    bands = [_collapse(chunks[p:p + width]) for p in range(0, len(chunks), width)]
    last = _end(bands)
    answers = [last]
    for i, job in edits:
        if rows[i] != job:
            rows[i] = job
            c = i // width
            start = c * width
            unit = _collapse(rows[start:start + width])
            if unit != chunks[c]:
                chunks[c] = unit
                b = c // width
                start = b * width
                bands[b] = _collapse(chunks[start:start + width])
                last = _end(bands)
        answers.append(last)
    return tuple(answers)


def _text(initial, edits):
    rows = list(initial)
    # One sorted origin per LF, including repeated origins within a fragment.
    origins = []
    for i, part in enumerate(rows):
        if 10 in part:
            origins.extend([i] * part.count(b'\n'))
    widths = list(map(len, b''.join(rows).split(b'\n')))
    best = max(widths)
    answers = [best]
    for i, new in edits:
        old = rows[i]
        if old == new:
            answers.append(best)
            continue
        rows[i] = new
        if 10 not in old and 10 not in new:
            delta = len(new) - len(old)
            if delta:
                line = bisect_left(origins, i)
                prior = widths[line]
                widths[line] = prior + delta
                if prior + delta > best:
                    best = prior + delta
                elif prior == best:
                    best = max(widths)
        else:
            # Lines touching i retain an exterior prefix and an exterior suffix.
            a = bisect_left(origins, i)
            b = bisect_right(origins, i, a)
            if a < b:
                left = widths[a] - old.find(b'\n')
                right = widths[b] - (len(old) - 1 - old.rfind(b'\n'))
            else:
                begin = origins[a - 1] + 1 if a else 0
                left = sum(map(len, rows[begin:i]))
                if begin:
                    prev = rows[begin - 1]
                    left += len(prev) - 1 - prev.rfind(b'\n')
                right = widths[a] - left - len(old)
            pieces = list(map(len, new.split(b'\n')))
            pieces[0] += left
            pieces[-1] += right
            widths[a:b + 1] = pieces
            origins[a:b] = [i] * (len(pieces) - 1)
            best = max(widths)
        answers.append(best)
    return tuple(answers)


def _section(rows, peak):
    fall = 0
    for x in rows:
        if x > peak:
            peak = x
        else:
            d = peak - x
            if d > fall:
                fall = d
    return peak, fall


def _tank(initial, edits):
    rows = list(initial)
    n = len(rows)
    if not n:
        return (0,)
    width = max(6, isqrt(n) // 2)
    peaks = [0]
    falls = []
    for start in range(0, n, width):
        peak, fall = _section(rows[start:start + width], peaks[-1])
        peaks.append(peak)
        falls.append(fall)
    best = max(falls)
    answers = [best]
    for i, value in edits:
        if rows[i] != value:
            rows[i] = value
            k = i // width
            start = k * width
            peak = peaks[k]
            lost = False
            while start < n:
                peak, fall = _section(rows[start:start + width], peak)
                if fall >= best:
                    best = fall
                    lost = False
                elif falls[k] == best:
                    lost = True
                falls[k] = fall
                k += 1
                if peaks[k] == peak:
                    break
                peaks[k] = peak
                start += width
            if lost:
                best = max(falls)
        answers.append(best)
    return tuple(answers)


def competitor(payload):
    kind, initial, edits = payload
    if kind == 'jobs':
        return _jobs(initial, edits)
    if kind == 'text':
        return _text(initial, edits)
    if kind == 'tank':
        return _tank(initial, edits)
    raise ValueError(kind)
