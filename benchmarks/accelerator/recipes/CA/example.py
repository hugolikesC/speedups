"""Pick four notices for a local five-a-side league's match board."""

import random
import re


_NOTICE = (
    r"\bFixture [0-9]+ @ ([01][0-9]|2[0-3]):([0-5][0-9]) Court [1-9][0-9]* "
    r"\[(?:(NEXT|MOVED)|(LIVE|FINAL) ([0-9]{1,2})-([0-9]{1,2}))\]"
)
_SLOTS = 4
_DAY = 24 * 60


def label():
    return "Highlight court moves and close games in league bulletins"


def _situation(fields):
    """Reduce a notice to the two facts used by the board editor."""
    hour, minute, pending, played, home, away = fields
    if played == "LIVE":
        return played, abs(int(home) - int(away))
    return pending or played, 60 * int(hour) + int(minute)


def _priority(situation):
    status, value = situation
    if status == "MOVED":
        return 5 * _DAY - value
    if status == "LIVE":
        return (4 if value <= 1 else 2) * _DAY - value
    if status == "NEXT":
        return 3 * _DAY - value
    return value  # Later kickoffs take precedence among final scores.


def direct(payload):
    scan = re.compile(_NOTICE).finditer

    def relevance(match):
        return _priority(_situation(match.groups()))

    replies = []
    for text in payload:
        ordered = sorted(scan(text), key=relevance, reverse=True)
        replies.append(tuple((m.start(), m.end(), m[0]) for m in ordered[:_SLOTS]))
    return tuple(replies)


def integrated(engine, payload):
    notices = engine.search(_NOTICE)
    board = engine.map(_situation).then(_priority).top(_SLOTS)
    replies = []
    for text in payload:
        hits, = notices.apply((text,))
        positions = board.apply(tuple(hit.values[1:] for hit in hits))
        replies.append(tuple((*hits[i].spans[0], hits[i].values[0]) for i in positions))
    return tuple(replies)


def _draw(rng, day, ongoing=False):
    waves = rng.randint(10, 12)
    first = 30 * rng.randint(16, 20)
    current = rng.randint(1, waves - 3) if ongoing else rng.randint(0, waves)
    clubs = list(range(1, 8 * waves + 1))
    rng.shuffle(clubs)
    rows = []
    for i in range(4 * waves):
        wave, court = divmod(i, 4)
        hour, minute = divmod(first + 40 * wave, 60)
        line = (f"Club {clubs[2 * i]} v Club {clubs[2 * i + 1]}  "
                f"Fixture {day * 100 + i + 1} @ {hour:02}:{minute:02}")
        if wave > current:
            rows.append([line, court + 1, "NEXT", 0, 0])
        else:
            status = "FINAL" if wave < current else "LIVE"
            rows.append([line, court + 1, status, rng.randrange(6), rng.randrange(6)])
    return rows, current


def _relocate(rng, rows, wave):
    # One spare court is available for each kickoff.
    row = rows[4 * wave + rng.randrange(4)]
    row[1:3] = [5, "MOVED"]


def _bulletin(day, rows):
    lines = [f"Five-a-side league • Match day {day}", "See the desk for court changes."]
    for line, court, status, home, away in rows:
        score = f" {home}-{away}" if status in ("LIVE", "FINAL") else ""
        lines.append(f"{line} Court {court} [{status}{score}]")
    return "\n".join(lines)


def inputs(seed):
    rng = random.Random(seed)
    day = rng.randint(1, 30)
    rows, current = _draw(rng, day, ongoing=True)
    live = rows[4 * current:4 * current + 4]
    rng.shuffle(live)
    local = []
    for poll in range(20):
        if poll in (4, 10):
            _relocate(rng, rows, current + (1 if poll == 4 else 2))
        elif 15 <= poll <= 18:
            live[poll - 15][2] = "FINAL"
        elif poll not in (0, 3, 8, 14, 19):
            rng.choice(live)[rng.choice((3, 4))] += 1
        local.append(_bulletin(day, rows))

    turnover = []
    for day in range(1, 21):
        rows, current = _draw(rng, day)
        for wave in range(current + 1, len(rows) // 4):
            if rng.randrange(5) == 0:
                _relocate(rng, rows, wave)
        turnover.append(_bulletin(day, rows))
    return {"local": tuple(local), "turnover": tuple(turnover)}
