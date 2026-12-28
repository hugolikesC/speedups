"""Decide when a local league bulletin can go out to the clubs."""

from random import Random


def label():
    return "League fixture and result bulletin release check"


def _score(rng):
    return b"%d-%d" % (rng.randrange(8), rng.randrange(8))


def _calendar(rng, league, finished):
    """Nine Saturday rounds, one court per division and five kickoffs."""
    rows = []
    for division in (b"A", b"B", b"C", b"D"):
        clubs = [division + b"%02d" % i for i in range(1, 11)]
        rng.shuffle(clubs)
        for week in range(1, 10):
            played = week <= finished
            for slot in range(5):
                rows.append([b"L%02d-%03d" % (league, len(rows) + 1),
                             b"W%02d-Sat" % week, clubs[slot], clubs[-slot - 1],
                             b"%02d:00" % (9 + slot), b"Court " + division,
                             b"F" if played else b"S", _score(rng) if played else b""])
            clubs = clubs[:1] + clubs[-1:] + clubs[1:-1]
    return rows


def _snapshot(rows):
    return b"".join(b"|".join(fields) + b"\n" for fields in rows)


def inputs(seed):
    rng = Random(seed)
    rows = _calendar(rng, 1, 4)
    moving, later = rng.sample([r for r in rows if r[1] > b"W05-Sat"], 2)
    kickoff = moving[4]
    moving[4] = moving[5] = b""
    local = [_snapshot(rows)]

    def revise(row, field, value):
        row[field] = value
        local.append(_snapshot(rows))

    revise(moving, 4, kickoff)
    revise(moving, 5, b"Annex")
    final = rng.choice([r for r in rows if r[1] == b"W05-Sat" and r[4] == b"09:00"])
    revise(final, 6, b"F")
    revise(final, 7, b"2-1")
    revise(final, 7, b"3-1")
    revise(later, 5, b"")
    revise(later, 5, b"West Hall")

    # The feed starts sending a cup fixture before its fields are confirmed.
    cup = [b"L01-Cup", b"W10-Sat", rows[0][2], rows[-1][2], b"", b"", b"S", b""]
    rows.append(cup)
    local.append(_snapshot(rows)[:-1])
    local.append(_snapshot(rows))
    revise(cup, 5, b"Main Hall")
    revise(cup, 4, b"15:30")

    # A coordinator switches among independent league calendars.
    turnover = []
    for league in range(2, 14):
        other = _calendar(rng, league, rng.randrange(1, 9))
        for row in rng.sample(other, rng.randrange(4)):
            row[7 if row[6] == b"F" else rng.choice((4, 5))] = b""
        turnover.append(_snapshot(other))
    return {"local": tuple(local), "turnover": tuple(turnover)}


def _decision(document, complete, missing):
    if not document:
        return "empty", 0
    if not complete:
        return "receiving", missing
    return ("hold" if missing else "release"), missing


def direct(payload):
    replies = []
    for document in payload:
        # A run of three separators holds two gaps. count skips overlaps.
        missing = document.count(b"||")
        if missing:
            missing += document.count(b"|||")
        missing += document.count(b"F|\n")
        replies.append(_decision(document, document.endswith(b"\n"), missing))
    return tuple(replies)


_END, _TEXT, _F, _BAR, _F_BAR = range(5)


def _rules():
    lf, bar, final = 10, 124, 70
    table, weights = [], []
    for state in (_END, _TEXT, _F, _BAR, _F_BAR):
        row = bytearray([_TEXT]) * 256
        row[lf] = _END
        row[final] = _F
        row[bar] = _F_BAR if state == _F else _BAR
        points = [0] * 256
        if state in (_BAR, _F_BAR):
            points[bar] = 1
        if state == _F_BAR:
            points[lf] = 1
        table.append(bytes(row))
        weights.append(tuple(points))
    return tuple(table), tuple(weights)


def integrated(engine, payload):
    scanner = engine.scan(*_rules(), start=_END)
    replies = []
    old = None
    for document in payload:
        if old is None:
            terminal, missing = scanner.apply(document)
        else:
            a, b, p, q = engine.bounds(old, document)
            terminal, missing = scanner.edit(a, b, document[p:q])
        replies.append(_decision(document, terminal == _END, missing))
        old = document
    return tuple(replies)
