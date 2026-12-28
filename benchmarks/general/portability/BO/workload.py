"""Warehouse transfer status pages, one printable status line per transfer."""

from random import Random


CANCELLED = 0
PICK = 1
DISPATCH = 2
RECEIVE = 3
INSPECT = 4
SIGN_OFF = 5
COMPLETE = 6
SHORT = 7
PAGE_SIZE = 24


def compute(row):
    """Return the transfer, route, priority status, affected units and days late."""
    if row[11]:
        return row[0], row[1], row[2], CANCELLED, 0, 0

    closed = row[10]
    late = (closed or row[9]) - row[8]
    if late < 0:
        late = 0

    damaged = row[7]
    if closed:
        units = row[3] - row[6] + damaged
        status = SHORT if units else COMPLETE
    elif damaged:
        status, units = INSPECT, damaged
    else:
        received = row[6]
        shipped = row[5]
        if received < shipped:
            status, units = RECEIVE, shipped - received
        else:
            picked = row[4]
            if shipped < picked:
                status, units = DISPATCH, picked - shipped
            else:
                units = row[3] - picked
                status = PICK if units else SIGN_OFF
    return row[0], row[1], row[2], status, units, late


def special(rows, requests):
    """Export the entire batch in input order, unpacking each row once."""
    lines = []
    append = lines.append
    for ref, src, dst, qty, picked, sent, got, bad, due, today, closed, void in rows:
        if void:
            append((ref, src, dst, CANCELLED, 0, 0))
            continue
        if closed:
            units = qty - got + bad
            status = SHORT if units else COMPLETE
        elif bad:
            status, units = INSPECT, bad
        elif sent > got:
            status, units = RECEIVE, sent - got
        elif picked > sent:
            status, units = DISPATCH, picked - sent
        elif qty > picked:
            status, units = PICK, qty - picked
        else:
            status, units = SIGN_OFF, 0
        lag = (closed or today) - due
        append((ref, src, dst, status, units, lag if lag > 0 else 0))
    return tuple(lines)


def _manifest(draw, count, backlog):
    today = 5000 + draw(365)
    first = 100000 + draw(900000)
    rows = []
    for ref in range(first, first + count):
        dst = 1 + draw(8)
        src = 1 + draw(7)
        if src >= dst:
            src += 1
        qty = (1 + draw(30)) * (1 + draw(8))
        due = today - draw(15) if backlog else today + draw(9) - 3
        closed = bad = void = 0
        stage = draw(100)
        if stage < 4:
            void = 1
            picked, sent, got = draw(qty + 1), 0, 0
        elif stage < (12 if backlog else 60):
            closed = today - draw(7)
            if not backlog:
                due = closed + draw(6) - 2
            picked = sent = got = qty
            if draw(10) == 0:
                got -= 1 + draw(min(qty, 4))
            if got and draw(12) == 0:
                bad = 1 + draw(min(got, 3))
        else:
            # Earlier consignments can already have reached the destination.
            got = draw(qty) if backlog or draw(4) == 0 else 0
            sent = picked = got
            progress = draw(100)
            if progress < 10:
                picked = sent = got = qty
                if draw(2):
                    bad = 1 + draw(min(got, 4))
            elif progress < (25 if backlog else 55):
                sent += 1 + draw(qty - got)
                picked = sent + draw(qty - sent + 1)
            elif progress < (65 if backlog else 80):
                picked += 1 + draw(qty - got)
        rows.append((ref, src, dst, qty, picked, sent, got, bad, due, today, closed, void))
    rows.sort(key=lambda r: (r[2], r[8], r[0]))
    return tuple(rows), ()


def cases(seed):
    random = Random(seed).random

    def draw(bound):
        return int(random() * bound)

    count = PAGE_SIZE * (12 + draw(4))
    return {'ordinary': _manifest(draw, count, False),
            'adverse': _manifest(draw, count, True)}
