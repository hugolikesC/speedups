"""Online prefix queries with operation-specific state representations."""

from math import isqrt


def _wrap(data, events):
    # Only the column drives later steps. Count line advances separately.
    columns = [0]
    breaks = 0
    replies = []
    for event in events:
        if type(event) is int:
            if event >= len(columns):
                col = columns[-1]
                for j in range(len(columns) - 1, event):
                    w = data[j]
                    end = col + w + (col != 0)
                    if w and end <= 40:
                        col = end
                    else:
                        col = w
                        breaks |= 1 << j
                    columns.append(col)
            replies.append(((breaks & ((1 << event) - 1)).bit_count(), columns[event]))
        else:
            i, w = event
            if data[i] == w:
                continue
            data[i] = w
            col = columns[i] if i < len(columns) else 0
            for j in range(i, len(columns) - 1):
                w = data[j]
                end = col + w + (col != 0)
                if w and end <= 40:
                    col = end
                    breaks &= ~(1 << j)
                else:
                    col = w
                    breaks |= 1 << j
                # Update the break first. Equal columns need not mean equal lines.
                if columns[j + 1] == col:
                    break
                columns[j + 1] = col
    return tuple(replies)


def _blend(data, events):
    colors = [(255, 255, 255)]
    replies = []
    for event in events:
        if type(event) is int:
            if event >= len(colors):
                r, g, b = colors[-1]
                for x, y, z, a in data[len(colors) - 1:event]:
                    t = 255 - a
                    r = (r * t + x * a + 127) // 255
                    g = (g * t + y * a + 127) // 255
                    b = (b * t + z * a + 127) // 255
                    colors.append((r, g, b))
            replies.append(colors[event])
        else:
            i, dab = event
            if data[i] == dab:
                continue
            data[i] = dab
            if i >= len(colors) - 1:
                continue
            r, g, b = colors[i]
            for j in range(i, len(colors) - 1):
                x, y, z, a = data[j]
                t = 255 - a
                r = (r * t + x * a + 127) // 255
                g = (g * t + y * a + 127) // 255
                b = (b * t + z * a + 127) // 255
                rgb = r, g, b
                if colors[j + 1] == rgb:
                    break
                colors[j + 1] = rgb
    return tuple(replies)


def _summary(data, lo, hi):
    # A block maps (p,b) to (max(p+u,f), max(b+v,p+w,g)).
    release, u, v = data[lo]
    w = u + v
    f = release + u
    g = f + v
    for i in range(lo + 1, hi):
        release, x, y = data[i]
        u += x
        v += y
        w = (u if u > w else w) + y
        f = (release if release > f else f) + x
        g = (f if f > g else g) + y
    return u, v, w, f, g


def _blocks(data, events, replies, span):
    n = len(data)
    count = (n + span - 1) // span
    blocks = [None] * count
    states = [(0, 0)] * (count + 1)
    valid = 0
    for event in events:
        if type(event) is int:
            stop = count if event == n else event // span
            if stop > valid:
                p, b = states[valid]
                for j in range(valid, stop):
                    block = blocks[j]
                    if block is None:
                        lo = j * span
                        block = blocks[j] = _summary(data, lo, min(n, lo + span))
                    u, v, w, f, g = block
                    cross = p + w
                    p += u
                    b += v
                    if p < f:
                        p = f
                    if b < cross:
                        b = cross
                    if b < g:
                        b = g
                    states[j + 1] = p, b
                valid = stop
            p, b = states[stop]
            for i in range(stop * span, event):
                release, x, y = data[i]
                p = (p if p > release else release) + x
                b = (b if b > p else p) + y
            replies.append((p, b))
        else:
            i, job = event
            if data[i] != job:
                data[i] = job
                j = i // span
                blocks[j] = None
                if j < valid:
                    valid = j
    return tuple(replies)


def _press(data, events):
    # Remain in simple prefix mode until an edit actually propagates far.
    span = isqrt(len(data)) + 1
    states = [(0, 0)]
    replies = []
    stream = iter(events)
    for event in stream:
        if type(event) is int:
            if event >= len(states):
                p, b = states[-1]
                for release, x, y in data[len(states) - 1:event]:
                    p = (p if p > release else release) + x
                    b = (b if b > p else p) + y
                    states.append((p, b))
            replies.append(states[event])
        else:
            i, job = event
            if data[i] == job:
                continue
            data[i] = job
            high = len(states) - 1
            if i >= high:
                continue
            p, b = states[i]
            limit = i + 2 * span
            for j in range(i, min(limit, high)):
                release, x, y = data[j]
                p = (p if p > release else release) + x
                b = (b if b > p else p) + y
                pair = p, b
                if pair == states[j + 1]:
                    break
                states[j + 1] = pair
            else:
                if limit < high:
                    del states
                    return _blocks(data, stream, replies, span)
    return tuple(replies)


def competitor(payload):
    tag, initial, events = payload
    data = list(initial)
    if tag == "press":
        return _press(data, events)
    if tag == "wrap":
        return _wrap(data, events)
    if tag == "blend":
        return _blend(data, events)
    raise ValueError("unknown operation")
