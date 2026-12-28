"""Local futsal league bulletins with highlighted calls to volunteer crews."""

import re
from random import Random


_TEAMS = ("Amber", "Blue", "Copper", "Gold", "Indigo", "Ivory",
          "Lime", "Maroon", "Navy", "Orange", "Silver", "Violet")
_VENUES = ("North Court", "South Court", "East Court", "West Court",
           "Lower Hall", "Upper Hall")
_NOTICES = ("", "Use the side entrance.", "@floor check the goals.",
            "@desk issue keys to @refs.", "Return spare bibs to @desk.")
_NOTES = ("", "", "Bring both kits.", "@refs collect team sheets.",
          "@scores confirm the tally with @refs.", "Leave a copy at @desk.")
_MENTION = r"(?<!\w)@(desk|floor|refs|scores)\b"


def label():
    return "Futsal league bulletin crew highlights"


def _select(fixture, read):
    week, home, away, note, minute, venue, phase = read(fixture)
    place, notice = read(venue)
    goals = None if phase == "Scheduled" else read("goals_" + fixture)
    return week, minute, place, home, away, phase, goals, notice, note


def _describe(game):
    week, minute, place, home, away, phase, goals, notice, note = game
    if goals is None:
        line = f"Scheduled | {home} v {away}"
    else:
        a, b = goals
        if phase == "Live":
            verdict = "Live"
        elif a == b:
            verdict = "Final draw"
        else:
            verdict = f"Final - {home if a > b else away} win"
        line = f"{verdict} | {home} {a}-{b} {away}"
    return week, minute, place, line, notice, note


def _render(details):
    week, minute, place, line, notice, note = details
    hour, part = divmod(minute, 60)
    text = f"Week {week} | {hour:02d}:{part:02d} | {place}\n{line}"
    if notice:
        text += "\n" + notice
    if note:
        text += "\n" + note
    return text


def direct(payload):
    setup, frames = payload
    fields = dict(setup)
    read = fields.__getitem__
    matches = re.compile(_MENTION).finditer
    results = []
    for changes, fixtures in frames:
        fields.update(changes)
        cards = []
        for key in fixtures:
            text = _render(_describe(_select(key, read)))
            tags = tuple((m[1], m.span()) for m in matches(text))
            cards.append((key, text, tags))
        results.append(tuple(cards))
    return tuple(results)


def integrated(engine, payload):
    setup, frames = payload
    cards = engine.watch(_select, dict(setup)).then(_describe).then(_render)
    crews = engine.search(_MENTION)
    results = []
    for changes, fixtures in frames:
        texts = cards.apply(fixtures, dict(changes))
        groups = crews.apply(texts)
        results.append(tuple(
            (key, text, tuple((hit.values[1], hit.spans[0]) for hit in hits))
            for key, text, hits in zip(fixtures, texts, groups)
        ))
    return tuple(results)


def _venues(draw):
    return tuple((f"C{i}", (name, _NOTICES[draw(len(_NOTICES))]))
                 for i, name in enumerate(_VENUES))


def _games(draw, week, phase):
    # A round-robin rotation keeps each team on just one court per hour.
    teams = list(_TEAMS)
    for i in range(len(teams) - 1, 0, -1):
        j = draw(i + 1)
        teams[i], teams[j] = teams[j], teams[i]
    games = {}
    for block in range(5):
        for court in range(6):
            key = f"W{week}G{6 * block + court + 1}"
            games[key] = (week, teams[court], teams[-1 - court], _NOTES[draw(len(_NOTES))],
                          540 + block * 60, f"C{court}", phase)
        teams.insert(1, teams.pop())
    return games


def _live_day(draw):
    games = _games(draw, 1 + draw(20), "Scheduled")
    keys = tuple(games)
    setup = (_venues(draw) + tuple(games.items())
             + tuple(("goals_" + key, (0, 0)) for key in keys))
    frames = []
    for start in range(0, len(keys), 6):
        current = keys[start:start + 6]
        # A strip of current matches above the full schedule.
        requests = current + keys
        i = draw(6)
        j = (i + 1 + draw(5)) % 6
        swaps = []
        for a, b in ((i, j), (j, i)):
            key = current[a]
            week, home, away, note, minute, _, phase = games[key]
            games[key] = (week, home, away, note, minute + 5, f"C{b}", phase)
            swaps.append((key, games[key]))
        frames.append((tuple(swaps), requests))
        frames.append((tuple((k, games[k][:-1] + ("Live",)) for k in current), requests))
        half = tuple(("goals_" + k, (draw(3), draw(3))) for k in current)
        frames.append((half, requests))
        notice = (f"C{i}", (_VENUES[i], "@desk bring a spare ball."))
        frames.append(((notice,), requests))
        scores = tuple((k, (a + draw(3), b + draw(3))) for k, (a, b) in half)
        finals = tuple((k, games[k][:-1] + ("Final",)) for k in current)
        frames.append((finals + scores, requests))
    return setup, tuple(frames)


def _archive(draw):
    # Reviewing completed matchdays brings an entirely new slate per page.
    setup = _venues(draw)
    frames = []
    for week in range(1, 19):
        games = _games(draw, week, "Final")
        goals = tuple(("goals_" + k, (draw(7), draw(7))) for k in games)
        venues = () if week == 1 else _venues(draw)
        frames.append((venues + tuple(games.items()) + goals, tuple(games)))
    return setup, tuple(frames)


def inputs(seed):
    random = Random(seed).random

    def draw(n):
        return int(random() * n)

    return {"local": _live_day(draw), "turnover": _archive(draw)}
