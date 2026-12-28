"""Reconcile individual warehouse transfer snapshots in units."""

from random import Random

STAGING = 0
DISPATCHED = 1
RECEIVING = 2
CLOSED = 3
CANCELLED = 4


def compute(row):
    """Return held at source, sent, pending, usable, damaged and variance."""
    stage = row[7]
    if stage == STAGING:
        return row[5], 0, 0, 0, 0, 0
    if stage == CANCELLED:
        return 0, 0, 0, 0, 0, 0

    pack = row[4]
    sent = row[8] * pack + row[9]
    if stage == DISPATCHED:
        return 0, sent, sent, 0, 0, 0

    received = row[10] * pack + row[11]
    damaged = row[12]
    if stage == RECEIVING and received < sent:
        return 0, sent, sent - received, received - damaged, damaged, 0
    return 0, sent, 0, received - damaged, damaged, received - sent


def special(rows, requests):
    """Direct batch reconciliation with no history or lookahead."""
    result = []
    append = result.append
    for row in rows:
        stage = row[7]
        if stage == STAGING:
            append((row[5], 0, 0, 0, 0, 0))
        elif stage == CANCELLED:
            append((0, 0, 0, 0, 0, 0))
        else:
            pack = row[4]
            sent = pack * row[8] + row[9]
            if stage == DISPATCHED:
                append((0, sent, sent, 0, 0, 0))
                continue
            total = pack * row[10] + row[11]
            held = row[12]
            balance = total - sent
            if balance < 0 and stage == RECEIVING:
                append((0, sent, -balance, total - held, held, 0))
            else:
                append((0, sent, 0, total - held, held, balance))
    return tuple(result)


def _ticket(number, pick):
    source = pick(6)
    destination = (source + 1 + pick(5)) % 6
    item = 100 + pick(40)
    pack = (6, 8, 12, 24)[item % 4]
    ordered = (8 + pick(7)) * pack + pick(pack)
    return number, source, destination, item, pack, ordered


def _snapshot(ticket, revision, stage, loaded, counted=0, damaged=0):
    pack = ticket[4]
    return (ticket + (revision, stage) + divmod(loaded, pack)
            + divmod(counted, pack) + (damaged,))


def _history(pick):
    rows = []
    cancelled = pick(16)
    recount = pick(5)
    for number in range(16):
        ticket = _ticket(number, pick)
        pack, ordered = ticket[4], ticket[5]
        start = len(rows)

        def emit(stage, loaded, counted=0, damaged=0):
            rows.append(_snapshot(ticket, len(rows) - start + 1, stage,
                                  loaded, counted, damaged))

        emit(STAGING, 0)
        if number == cancelled:
            emit(STAGING, pack)
            emit(CANCELLED, pack)
            continue

        loaded = ordered - pick(3)
        for units in range(pack, loaded, pack):
            emit(STAGING, units)
        emit(STAGING, loaded)
        emit(DISPATCHED, loaded)
        emit(RECEIVING, loaded)
        counted = loaded + (-2, -1, 0, 0, 0, 0, 1, 2)[pick(8)]
        for units in range(pack, counted, pack):
            emit(RECEIVING, loaded, units)
        if number % 5 == recount:
            # Duplicate carton scan before a dock recount.
            emit(RECEIVING, loaded, counted + pack)
        emit(RECEIVING, loaded, counted)
        damaged = (0, 0, 0, 1, 2)[pick(5)]
        if damaged:
            emit(RECEIVING, loaded, counted, damaged)
        emit(CLOSED, loaded, counted, damaged)
    return tuple(rows)


def _inbox(pick, size):
    rows = []
    stages = (STAGING, DISPATCHED, RECEIVING, RECEIVING, CLOSED, CLOSED, CANCELLED)
    for number in range(size):
        ticket = _ticket(number, pick)
        stage = stages[pick(len(stages))]
        ordered = ticket[5]
        loaded = ordered - pick(3)
        counted = damaged = 0
        if stage in (STAGING, CANCELLED):
            loaded = pick(ordered + 1)
        elif stage in (RECEIVING, CLOSED):
            counted = pick(loaded + 2) if stage == RECEIVING else loaded + pick(7) - 3
            damaged = pick(min(4, counted + 1))
        rows.append(_snapshot(ticket, 1 + pick(40), stage, loaded, counted, damaged))
    return tuple(rows)


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(n * draw())

    ordinary = _history(pick)
    adverse = _inbox(pick, len(ordinary))
    return {"ordinary": (ordinary, ()), "adverse": (adverse, ())}
