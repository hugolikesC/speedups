"""Project the next games from local league court bulletins."""

import re
from operator import sub
from random import Random


_GAME = (rb"(?m)^GAME (?:A|B|GOLD|BRONZE) ([EW][0-9]+) ([0-9]{2}):([0-9]{2})"
         rb"(?: (T[0-9]+) ([0-9]+)-([0-9]+) (T[0-9]+))?$")


def label():
    return "League medal games from live court bulletins"


def _draw(rng, division):
    start = 480 + 120 * (division // 4)
    lane = division % 4 + 1
    courts = [b"E%d" % lane, b"W%d" % lane]
    teams = [b"T%02d" % (4 * division + j) for j in range(1, 5)]
    rng.shuffle(teams)
    rng.shuffle(courts)
    games = [[court, start + rng.choice((0, 5, 10)), teams[2 * i],
              rng.randrange(4), rng.randrange(4), teams[2 * i + 1]]
             for i, court in enumerate(courts)]
    rng.shuffle(courts)
    games.extend([court, start + rng.choice((45, 50, 55, 60))] for court in courts)
    return games


def _edit(rng, games):
    action = rng.randrange(5)
    if action < 3:
        games[rng.randrange(2)][rng.choice((3, 4))] += 1
    elif action == 3:
        i = rng.choice((0, 2))
        games[i][0], games[i + 1][0] = games[i + 1][0], games[i][0]
    else:
        rng.choice(games)[1] += 5


def _bulletin(division, games):
    lines = [b"Division %02d - provisional" % (division + 1)]
    for stage, (court, start, *teams) in zip((b"A", b"B", b"GOLD", b"BRONZE"), games):
        line = b"GAME %s %s %02d:%02d" % (stage, court, start // 60, start % 60)
        if teams:
            line += b" %s %d-%d %s" % tuple(teams)
        lines.append(line)
    return b"\n".join(lines)


def inputs(seed):
    rng = Random(seed)
    streams = {}
    for name in ("local", "turnover"):
        frames = []
        for step in range(24):
            if not step or name == "turnover":
                boards = [_draw(rng, i) for i in range(16)]
            else:
                for games in rng.sample(boards, rng.randint(1, 3)):
                    _edit(rng, games)
            frames.append(tuple(_bulletin(i, games) for i, games in enumerate(boards)))
        streams[name] = tuple(frames)
    return streams


def _parse(court, hour, minute, left, a, b, right):
    start = int(hour) * 60 + int(minute)
    if left is None:
        return court, start
    return court, start, left, int(a), int(b), right


def _ready(origin, start, destination):
    return start + 25 + 15 + (10 if origin[0] != destination[0] else 0)


def _notice(stage, first, second, court, start):
    return b"%s %s v %s at %s %02d:%02d" % (
        stage, first, second, court, start // 60, start % 60)


def _qualifiers(game):
    _, _, left, a, b, right = game
    if a == b:
        return b"TBD", b"TBD"
    return (left, right) if a > b else (right, left)


def direct(payload):
    pattern = re.compile(_GAME)
    answers = []
    for frame in payload:
        notices = []
        for board in frame:
            a, b, gold, bronze = (_parse(*m.groups()) for m in pattern.finditer(board))
            aw, al = _qualifiers(a)
            bw, bl = _qualifiers(b)
            for stage, first, second, (court, booked) in (
                    (b"GOLD", aw, bw, gold), (b"BRONZE", al, bl, bronze)):
                start = max(booked, _ready(a[0], a[1], court), _ready(b[0], b[1], court))
                notices.append(_notice(stage, first, second, court, start))
        answers.append(tuple(notices))
    return tuple(answers)


def _pick(margin, first, second):
    return first if margin > 0 else second if margin < 0 else b"TBD"


def _places(graph, game):
    _, _, left, a, b, right = game
    margin = graph.call(sub, a, b)
    return graph.call(_pick, margin, left, right), graph.call(_pick, margin, right, left)


def integrated(engine, payload):
    search = engine.search(_GAME)
    graph = engine.graph()
    frames = iter(payload)
    previous = search.apply(next(frames))
    sources, targets = [], []
    gold_label, bronze_label = graph.input(b"GOLD"), graph.input(b"BRONZE")
    for hits in previous:
        rows = tuple(tuple(map(graph.input, _parse(*hit.values[1:]))) for hit in hits)
        sources.append(rows)
        a, b, gold, bronze = rows
        aw, al = _places(graph, a)
        bw, bl = _places(graph, b)
        for stage, first, second, (court, booked) in (
                (gold_label, aw, bw, gold), (bronze_label, al, bl, bronze)):
            ready_a = graph.call(_ready, a[0], a[1], court)
            ready_b = graph.call(_ready, b[0], b[1], court)
            start = graph.call(max, booked, ready_a, ready_b)
            targets.append(graph.call(_notice, stage, first, second, court, start))

    schedule = graph.compile(*targets)
    answers = [schedule.apply({})]
    for frame in frames:
        current = search.apply(frame)
        edits = {}
        for before, after, rows in zip(previous, current, sources):
            if before != after:
                for old, hit, refs in zip(before, after, rows):
                    if old.values != hit.values:
                        edits.update(zip(refs, _parse(*hit.values[1:])))
        answers.append(schedule.apply(edits))
        previous = current
    return tuple(answers)
