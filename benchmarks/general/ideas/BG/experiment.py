"""Fold every observed version of a sequence after queued positional splices."""

from dataclasses import dataclass


@dataclass
class Work:
    calls: int = 0
    writes: int = 0
    shifts: int = 0
    comparisons: int = 0
    scans: int = 0
    pieces: int = 0
    slots: int = 0
    probes: int = 0
    stores: int = 0
    peak: int = 0
    late_saved: int = 0


def _fold(data, lo, hi, state, step, w):
    w.calls += hi - lo
    for i in range(lo, hi):
        state = step(state, data[i])
    return state


def direct(data, queue, seed, step, w):
    """One complete fold per observed edit version. Cache unchanged reads."""
    live = list(data)
    w.writes += len(live)
    answers = []
    dirty = True
    for at, drop, put, read in queue:
        if drop or put:
            w.writes += len(put)
            if drop != len(put):
                w.shifts += len(live) - at - drop
            live[at:at + drop] = put
            dirty = True
        if read:
            if dirty:
                result = _fold(live, 0, len(live), seed, step, w)
                dirty = False
            answers.append(result)
    return tuple(answers), tuple(live)


def aligned(data, queue, seed, step, w):
    """Reuse a prefix, then stop at equal state in the surviving suffix."""
    live = list(data)
    states = [None] * len(live)
    w.writes += 2 * len(live)
    first, end = 0, len(live)
    answers = []
    for at, drop, put, read in queue:
        if drop or put:
            m = len(put)
            first = min(first, at)
            end = max(at + m, end + m - drop)
            w.writes += 2 * m
            if drop != m:
                w.shifts += 2 * (len(live) - at - drop)
            live[at:at + drop] = put
            states[at:at + drop] = [None] * m
        if read:
            state = states[first - 1] if first else seed
            for i in range(first, len(live)):
                w.calls += 1
                state = step(state, live[i])
                if i >= end:
                    w.comparisons += 1
                    if state == states[i]:
                        break
                states[i] = state
                w.writes += 1
            answers.append(states[-1] if states else seed)
            first, end = len(live), 0
    return tuple(answers), tuple(live)


def _cut(pieces, pos, w):
    """Split at a current rank. Closed pieces take no space at this rank."""
    if not pos:
        return 0
    for j, (src, lo, hi, born, dead) in enumerate(pieces):
        w.scans += 1
        if dead is not None:
            continue
        if pos < hi - lo:
            w.shifts += len(pieces) - j - 1
            w.writes += 2
            pieces[j] = (src, lo, lo + pos, born, None)
            pieces.insert(j + 1, (src, lo + pos, hi, born, None))
            return j + 1
        pos -= hi - lo
        if not pos:
            return j + 1
    raise ValueError("out-of-range splice")


def _layout(data, queue, w):
    # A piece lives over a half-open interval of answer slots.
    pieces = [(data, 0, len(data), 0, None)] if data else []
    w.writes += len(pieces)
    q = 0
    for at, drop, put, read in queue:
        if drop or put:
            left = _cut(pieces, at, w)
            if drop:
                right = _cut(pieces, at + drop, w)
                for j in range(left, right):
                    src, lo, hi, born, dead = pieces[j]
                    w.scans += 1
                    if dead is None:
                        pieces[j] = (src, lo, hi, born, q)
                        w.writes += 1
            if put:
                w.shifts += len(pieces) - left
                pieces.insert(left, (put, 0, len(put), q, None))
                w.writes += 1
        q += read
    w.pieces = len(pieces)
    return pieces, q


def _share(src, lo, hi, start, stop, states, step, w):
    """Memoize suffix results within just this piece, at offsets 0,1,5,21,..."""
    if start == stop:
        return
    w.slots += stop - start
    if stop == start + 1:
        states[start] = _fold(src, lo, hi, states[start], step, w)
        return

    memo = {}
    missing = object()
    for t in range(start, stop):
        state = states[t]
        path = []
        i, width = lo, 1
        while i < hi:
            key = (i, state)
            w.probes += 1
            result = memo.get(key, missing)
            if result is not missing:
                if i != lo:
                    w.late_saved += hi - i
                state = result
                break
            if t + 1 < stop:
                path.append(key)
            end = min(i + width, hi)
            state = _fold(src, i, end, state, step, w)
            i, width = end, width * 4
        for key in path:
            memo[key] = state
        w.stores += len(path)
        states[t] = state
    w.peak = max(w.peak, len(memo))


def coalesced(data, queue, seed, step, w):
    pieces, q = _layout(data, queue, w)
    states = [seed] * q
    for src, lo, hi, born, dead in pieces:
        w.scans += 1
        _share(src, lo, hi, born, q if dead is None else dead, states, step, w)
    w.scans += len(pieces)
    final = tuple(src[i] for src, lo, hi, _, dead in pieces
                  if dead is None for i in range(lo, hi))
    return tuple(states), final


def choose(data, queue):
    """One linear metadata pass. No state transitions or future reply oracle."""
    n = fresh = len(data)
    dirty = replay = compulsory = edits = views = full = 0
    changed = True
    for at, drop, put, read in queue:
        if drop or put:
            edits += 1
            changed = True
            n += len(put) - drop
            dirty = min(dirty, at)
            fresh = max(0, fresh - drop) + len(put)
        if read:
            views += 1
            if changed:
                full += n
                changed = False
            replay += n - dirty
            compulsory += fresh
            fresh, dirty = 0, n
    if views < 2 or full == compulsory:
        return direct
    if replay - compulsory <= edits * (edits + views):
        return aligned
    return coalesced


def fields(state, char):
    quoted, escaped, count = state
    if escaped:
        return quoted, False, count
    if char == "\\":
        return quoted, True, count
    if char == '"':
        return not quoted, False, count
    return quoted, False, count + int(char == "," and not quoted)


def stock(state, delta):
    available, missed = state
    total = available + delta
    return (total, missed) if total >= 0 else (0, missed - total)


def over(rgb, layer):
    red, green, blue, alpha = layer
    rest = 255 - alpha
    return ((rgb[0] * rest + red * alpha + 127) // 255,
            (rgb[1] * rest + green * alpha + 127) // 255,
            (rgb[2] * rest + blue * alpha + 127) // 255)


def _patch(at, replacements):
    previous = 0
    edits = []
    for put in replacements:
        edits.append((at, previous, put, True))
        previous = len(put)
    return tuple(edits)


def cases():
    row = tuple('a,"b,c",d\\,e,' * 128)
    labels = (tuple(str(i) + ('"' if i % 2 else '')) for i in range(32))
    yield 'fields', row, _patch(3, labels), (False, False, 1), fields

    log = (3, -2, -1) * 300 + (-9, 12) + (1, -1) * 480
    edits = []
    posted = []
    for i in range(32):
        at, load = 11 * i % 95, 1 + i % 5
        change = (2, -3, 1, 0)[i % 4]
        edits.append((at, 0, (load,), False))
        edits.append((at + 1, 0, (change - load,), True))
        posted.append(edits[-2])
        posted.append((at + 1, 0, (change - load,), False))
        posted.append((len(log) + 3 * i + 2, 0, (4,), True))
    yield 'stock', log, tuple(edits), (8, 0), stock
    yield 'posted', log, tuple(posted), (8, 0), stock

    layers = ((11, 30, 90, 15), (13, 90, 60, 10), (80, 40, 110, 21)) * 576
    paints = tuple(((i * 8, 255 - i * 8, i * 4, 210),) for i in range(32))
    yield 'pixel', layers, _patch(5, paints), (22, 33, 44), over
    varied = (paints[i * 13 % 32] for i in range(32))
    yield 'permuted', layers, _patch(5, varied), (22, 33, 44), over

    steady = (1, -1) * 768
    rising = _patch(0, ((i + 1,) for i in range(32)))
    yield 'distinct', steady, rising, (0, 0), stock
    append = tuple((len(steady) + i, 0, (1,), True) for i in range(32))
    yield 'append', steady, append, (0, 0), stock
    full = tuple((0, 512, (i, -1) * 256, True) for i in range(32))
    yield 'replace', steady[:512], full, (0, 0), stock
    tiny = tuple((i * 7 % 48, 1, (i % 3,), True) for i in range(48))
    yield 'tiny', steady[:48], tiny, (0, 0), stock


def main():
    for name, data, queue, seed, step in cases():
        choice = choose(data, queue)
        print(name, 'queue', len(queue), 'plan', choice.__name__)
        reference = None
        for fn in (direct, aligned, coalesced):
            w = Work()
            result = fn(data, queue, seed, step, w)
            if reference is None:
                reference = result
                print('answers', len(result[0]), 'distinct', len(set(result[0])),
                      'final length', len(result[1]))
            assert result == reference
            print(fn.__name__, w)


if __name__ == '__main__':
    main()
