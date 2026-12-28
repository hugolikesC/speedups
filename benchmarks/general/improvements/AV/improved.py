"""Deferred prefix repair with lazy dyadic transfers for long dependencies."""

from heapq import heappop, heappush
from itertools import chain


# Group small runs to bound the number of tree objects. Neither constant
# affects answers. A cold repair gets two such groups before promotion.
_LEAF = 8
_RUN = 2 * _LEAF


def _integer_job(job):
    r, x, y = job
    return type(r) is int and type(x) is int and type(y) is int


def _ordered_press(data, stream, out):
    """Preserve the original order of additions when times can round."""
    data = list(data)
    states = [(0, 0)]
    for event in stream:
        if type(event) is int:
            if event >= len(states):
                p, b = states[-1]
                for r, x, y in data[len(states) - 1:event]:
                    p = max(p, r) + x
                    b = max(b, p) + y
                    states.append((p, b))
            out.append(states[event])
        else:
            i, job = event
            data[i] = job
            del states[i + 1:]
    return tuple(out)


def _press_tail(data, lo, hi, pair):
    p, b = pair
    for i in range(lo, hi):
        release, x, y = data[i]
        p = (p if p > release else release) + x
        b = (b if b > p else p) + y
    return p, b


def _apply(pair, summary):
    p, b = pair
    u, v, w, f, g = summary
    cross = p + w
    p += u
    b += v
    if b < cross:
        b = cross
    return (p if p > f else f), (b if b > g else g)


def _press_node(tree, data, node, lo, span):
    """A concrete pair along the left spine, five coefficients elsewhere."""
    prior = tree[node]
    if prior is not None:
        return prior
    if span == _LEAF:
        hi = min(lo + span, len(data))
        if lo == 0:
            answer = _press_tail(data, 0, hi, (0, 0))
        else:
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
            answer = u, v, w, f, g
    else:
        half = span >> 1
        left = _press_node(tree, data, node * 2, lo, half)
        right = _press_node(tree, data, node * 2 + 1, lo + half, half)
        if lo == 0:
            answer = _apply(left, right)
        else:
            u, v, w, f, g = left
            x, y, z, r, s = right
            answer = (u + x, v + y, max(w + y, u + z),
                      max(f + x, r), max(g + y, f + z, s))
    tree[node] = answer
    return answer


def _small(data, lo, hi, lane, control):
    """Return the next control and an additive output independent of its base."""
    lines = 0
    if lane < 0:
        for i in range(lo, hi):
            width = data[i]
            end = control + width + (control > 0)
            if width and end <= 40:
                control = end
            else:
                control = width
                lines += 1
    else:
        for i in range(lo, hi):
            dab = data[i]
            control += ((dab[lane] - control) * dab[3] + 127) // 255
    return control, lines


def _fixed(data, lo, hi, lane):
    """An interval of intensities left unchanged by every dab in this leaf."""
    low, high = 0, 255
    for i in range(lo, hi):
        dab = data[i]
        if dab[3]:
            radius = 127 // dab[3]
            low = max(low, dab[lane] - radius)
            high = min(high, dab[lane] + radius)
            if high < low:
                return None
    return low, high


def _finite_node(tree, data, node, lo, span, lane, control):
    """Store points on demand and certify whole intervals of fixed points."""
    table = tree[node]
    if table is not None:
        if not lo:
            return table
        prior = table.get(control)
        if prior is not None:
            return prior
        fixed = table.get(None)
        if fixed is not None and fixed[0] <= control <= fixed[1]:
            return control, 0
    certify = lo and lane >= 0 and table is None
    fixed = None
    if span == _LEAF:
        hi = min(lo + span, len(data))
        if certify:
            fixed = _fixed(data, lo, hi, lane)
        if fixed is not None and fixed[0] <= control <= fixed[1]:
            answer = control, 0
        else:
            answer = _small(data, lo, hi, lane, control)
    else:
        half = span >> 1
        mid, a = _finite_node(tree, data, 2 * node, lo, half, lane, control)
        end, b = _finite_node(tree, data, 2 * node + 1, lo + half, half, lane, mid)
        answer = end, a + b
        if certify:
            left = tree[2 * node].get(None)
            right = tree[2 * node + 1].get(None)
            if left is not None and right is not None:
                low, high = max(left[0], right[0]), min(left[1], right[1])
                if low <= high:
                    fixed = low, high
    if lo == 0:
        tree[node] = answer  # This prefix always has the same incoming control.
    else:
        if table is None:
            table = tree[node] = {}
            if fixed is not None:
                table[None] = fixed
        table[control] = answer
    return answer


def _read(tree, data, base, k, lane):
    # Decompose the covered leaves into maximal aligned subtrees, left first.
    # A clipped final leaf is complete when reading to the end.
    remaining = (k + _LEAF - 1) // _LEAF if k == len(data) else k // _LEAF
    block = lines = 0
    control = 0 if lane == -1 else 255
    pair = (0, 0)
    while remaining:
        level = remaining.bit_length() - 1
        count = 1 << level
        node = (base + block) >> level
        lo, span = block * _LEAF, count * _LEAF
        if lane is None:
            part = _press_node(tree, data, node, lo, span)
            pair = part if not block else _apply(pair, part)
        else:
            control, delta = _finite_node(tree, data, node, lo, span, lane, control)
            lines += delta
        remaining -= count
        block += count
    lo = block * _LEAF
    if lane is None:
        return pair if lo >= k else _press_tail(data, lo, k, pair)
    if lo < k:
        control, delta = _small(data, lo, k, lane, control)
        lines += delta
    return (lines, control) if lane == -1 else control


def _indexed(tag, data, stream, out):
    blocks = (len(data) + _LEAF - 1) // _LEAF
    base = 1 << (blocks - 1).bit_length()
    lanes = (0, 1, 2) if tag == "blend" else ((-1,) if tag == "wrap" else (None,))
    trees = [[None] * (2 * base) for _ in lanes]
    stream = iter(stream)
    for event in stream:
        if type(event) is int:
            if tag == "blend":
                out.append(tuple(_read(trees[c], data, base, event, c) for c in lanes))
            else:
                out.append(_read(trees[0], data, base, event, lanes[0]))
            continue
        i, value = event
        if tag == "press" and not _integer_job(value):
            return _ordered_press(data, chain((event,), stream), out)
        old = data[i]
        if old == value:
            continue
        data[i] = value
        for lane, tree in zip(lanes, trees):
            if tag == "blend" and old[3] == value[3] and old[lane] == value[lane]:
                continue
            node = base + i // _LEAF
            # Complete parent entries were built using both children.
            while node and tree[node] is not None:
                tree[node] = None
                node >>= 1
    return tuple(out)


def improved(payload):
    tag, initial, events = payload
    data = initial if type(initial) is tuple else list(initial)
    if tag == "wrap":
        states = [0]
        breaks = bytearray()
        line_total = 0
        # Bound bytes inspected by native counts on interior queries.
        budget = 64 * len(data)
    elif tag == "press":
        states = [(0, 0)]
    elif tag == "blend":
        states = [(255, 255, 255)]
    else:
        raise ValueError("unknown operation")
    high = 0
    marks = []
    marked = set()
    out = []
    stream = iter(events)
    for event in stream:
        if type(event) is not int:
            i, item = event
            if tag == "press" and not _integer_job(item):
                return _ordered_press(data, chain((event,), stream), out)
            if i >= high or item != data[i]:
                if type(data) is tuple:
                    data = list(data)
                data[i] = item
                if i < high and i not in marked:
                    heappush(marks, i)
                    marked.add(i)
            continue

        k = event
        promote = False
        if tag == "wrap" and k < high:
            budget -= min(k, high - k)
            promote = budget < 0
        while not promote and marks and marks[0] < k:
            i = marks[0]
            stop = min(high, k, i + _RUN)
            matched = False
            if tag == "press":
                p, b = states[i]
                for j in range(i, stop):
                    release, x, y = data[j]
                    p = (p if p > release else release) + x
                    b = (b if b > p else p) + y
                    pair = p, b
                    if pair == states[j + 1]:
                        matched = True
                        break
                    states[j + 1] = pair
            elif tag == "wrap":
                col = states[i]
                for j in range(i, stop):
                    w = data[j]
                    end = col + w + (col > 0)
                    if w and end <= 40:
                        col = end
                        if breaks[j]:
                            breaks[j] = 0
                            line_total -= 1
                    else:
                        col = w
                        if not breaks[j]:
                            breaks[j] = 1
                            line_total += 1
                    if col == states[j + 1]:
                        matched = True
                        break
                    states[j + 1] = col
            else:
                r, g, b = states[i]
                for j in range(i, stop):
                    x, y, z, a = data[j]
                    r += ((x - r) * a + 127) // 255
                    g += ((y - g) * a + 127) // 255
                    b += ((z - b) * a + 127) // 255
                    rgb = r, g, b
                    if rgb == states[j + 1]:
                        matched = True
                        break
                    states[j + 1] = rgb

            while marks and marks[0] <= j:
                marked.remove(heappop(marks))
            if not matched and stop < high:
                if stop < k:
                    promote = True
                elif stop not in marked:
                    marked.add(stop)
                    heappush(marks, stop)

        if promote:
            # Only current data survive. Reconsider this read in the new mode.
            del states, marks, marked
            if tag == "wrap":
                del breaks
            if tag == "press" and not all(map(_integer_job, data[high:])):
                return _ordered_press(data, chain((k,), stream), out)
            if type(data) is tuple:
                data = list(data)
            return _indexed(tag, data, chain((k,), stream), out)

        if k > high:
            if tag == "press":
                p, b = states[-1]
                for release, x, y in data[high:k]:
                    if type(release) is not int or type(x) is not int or type(y) is not int:
                        return _ordered_press(data, chain((k,), stream), out)
                    p = (p if p > release else release) + x
                    b = (b if b > p else p) + y
                    states.append((p, b))
            elif tag == "wrap":
                col = states[-1]
                for w in data[high:k]:
                    end = col + w + (col > 0)
                    if w and end <= 40:
                        col = end
                        breaks.append(0)
                    else:
                        col = w
                        breaks.append(1)
                        line_total += 1
                    states.append(col)
            else:
                r, g, b = states[-1]
                for x, y, z, a in data[high:k]:
                    r += ((x - r) * a + 127) // 255
                    g += ((y - g) * a + 127) // 255
                    b += ((z - b) * a + 127) // 255
                    states.append((r, g, b))
            high = k
        if tag == "wrap":
            # The stored total includes stale flags beyond k. Subtracting
            # those same flags is valid even with deferred edits there.
            if k == high:
                lines = line_total
            elif k <= high - k:
                lines = breaks.count(1, 0, k)
            else:
                lines = line_total - breaks.count(1, k, high)
            out.append((lines, states[k]))
        else:
            out.append(states[k])
    return tuple(out)
