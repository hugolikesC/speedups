"""Export one complete package status record per tracking snapshot."""

from random import Random


_DAY = 1440
_HOLD = 2 * _DAY


def compute(row):
    """Return reference, status, latest scan, window bounds and overdue minutes."""
    ref = row[0]
    returned = row[11]
    if returned:
        return ref, 9, returned, 0, 0, 0
    received = row[10]
    ready = row[9]
    if received:
        return ref, 8 if ready else 7, received, 0, 0, 0

    now = row[1]
    if ready:
        close = ready + _HOLD
        if now > close:
            return ref, 10, ready, ready, close, now - close
        return ref, 6, ready, ready, close, 0

    start, close = row[2], row[3]
    missed = row[8]
    van = row[7]
    if missed:
        shift = (missed // _DAY + 1 - start // _DAY) * _DAY
        start += shift
        close += shift
    if missed and missed >= van:
        status, latest = 5, missed
    elif van:
        status, latest = 4, van
    elif (depot := row[6]):
        status, latest = 3, depot
    elif (intake := row[5]):
        status, latest = 2, intake
    else:
        status, latest = 1, row[4]
    return ref, status, latest, start, close, now - close if now > close else 0


def special(rows, requests):
    """Render the entire batch in a single pass, unpacking the raw records."""
    out = []
    for ref, now, start, close, label, intake, depot, van, miss, ready, signed, back in rows:
        if back:
            out.append((ref, 9, back, 0, 0, 0))
            continue
        if signed:
            out.append((ref, 8 if ready else 7, signed, 0, 0, 0))
            continue
        if ready:
            start, close = ready, ready + _HOLD
            status, latest = (10 if now > close else 6), ready
        elif miss:
            retry = (miss // _DAY + 1) * _DAY + start % _DAY
            start, close = retry, retry + (close - start)
            if van > miss:
                status, latest = 4, van
            else:
                status, latest = 5, miss
        elif van:
            status, latest = 4, van
        elif depot:
            status, latest = 3, depot
        elif intake:
            status, latest = 2, intake
        else:
            status, latest = 1, label
        out.append((ref, status, latest, start, close, now - close if now > close else 0))
    return tuple(out)


def _manifest(pick, now, first_ref, exceptions):
    rows = []
    today = now - now % _DAY
    offsets = (-1, -1, -1, -2, -2, -3, -4) if exceptions else (-1, 0, 0, 0, 1, 2)
    for ref in range(first_ref, first_ref + 384):
        day = today + offsets[pick(len(offsets))] * _DAY
        start = day + 480 + 30 * pick(16)
        close = start + 60 + 30 * pick(3)
        label = day - 2 * _DAY + 420 + pick(180)
        intake = day - _DAY + 660 + pick(180)
        depot = day + 240 + pick(121)
        van = day + (960 if pick(12) == 0 else 420) + pick(46)
        attempt = max(start + pick(181), van + 15)
        miss = ready = signed = back = 0
        if exceptions or pick(8) == 0:
            miss = attempt
            outcome = pick(10)
            if outcome < 5:
                retry = day + _DAY + 420 + pick(46)
                if retry <= now:
                    van = retry
                signed = start + _DAY + pick(181)
            elif outcome < 9:
                ready = miss + 60 + pick(180)
                if pick(3) == 0:
                    back = ready + _HOLD + 1 + pick(_DAY)
                else:
                    signed = ready + 1 + pick(_HOLD)
            # Otherwise the parcel is still awaiting a second dispatch.
        else:
            signed = attempt
        scans = (label, intake, depot, van, miss, ready, signed, back)
        rows.append((ref, now, start, close) + tuple(t if t <= now else 0 for t in scans))
    return tuple(rows), ()


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    now = (100 + pick(30)) * _DAY + 840 + pick(91)
    first = 100000 + pick(50000)
    return {"ordinary": _manifest(pick, now, first, False),
            "adverse": _manifest(pick, now, first + 1000, True)}
