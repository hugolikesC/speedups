"""Choose the rehearsal slots most likely to overrun a scene change."""

from functools import cache
from operator import itemgetter
from random import Random


def label():
    return "Theatre rehearsal slots ranked by scene change overrun"


def _duration(sheet):
    # Each crew works in sheet order. A move can also wait for an earlier cue.
    free = [0, 0, 0]
    finished = [0]  # Cue numbers start at one. Zero means no extra wait.
    for crew, after, seconds in sheet:
        end = max(free[crew], finished[after]) + seconds
        free[crew] = end
        finished.append(end)
    return max(free)


def direct(payload):
    (k, sheets), frames = payload

    @cache
    def duration(sheet_id):
        return _duration(sheets[sheet_id])

    scores = [0] * len(frames[0])
    slots = range(len(scores))
    replies = []
    for rows in frames:
        for slot, window, sheet_id in rows:
            scores[slot] = duration(sheet_id) - window
        leaders = sorted(slots, key=scores.__getitem__, reverse=True)
        replies.append(tuple(leaders[:k]))
    return tuple(replies)


def integrated(engine, payload):
    (k, sheets), frames = payload
    duration = engine.map(lambda row: _duration(sheets[row[2]]), key=itemgetter(2))

    opening = frames[0]
    initial = tuple(seconds - row[1]
                    for row, seconds in zip(opening, duration.apply(opening)))
    ranking = engine.rank(initial, k)
    replies = [ranking.apply(())]
    for rows in frames[1:]:
        # Keep each occurrence, even for two runs using the very same sheet.
        edits = tuple((slot, seconds - window)
                      for (slot, window, _), seconds in zip(rows, duration.apply(rows)))
        replies.append(ranking.apply(edits))
    return tuple(replies)


def _sheet(rng):
    moves = []
    for i in range(rng.randint(8, 15)):
        after = rng.randint(max(1, i - 3), i) if i and rng.randrange(3) == 0 else 0
        moves.append((rng.randrange(3), after, rng.randint(4, 18)))
    return tuple(moves)


def inputs(seed):
    rng = Random(seed)
    scenes = 24
    runs = 8
    # A standard change and an alternate staging for each scene.
    sheets = tuple(_sheet(rng) for _ in range(2 * scenes))
    opening = tuple((slot, rng.randrange(45, 105, 5), slot % scenes)
                    for slot in range(runs * scenes))

    def proposals(turnover):
        current = list(opening)
        frames = [opening]
        for revision in range(23):
            if turnover:
                selected = rng.sample(range(len(opening)), rng.randint(96, 150))
            else:
                start = (revision // 3) * scenes
                selected = rng.sample(range(start, start + scenes), rng.randint(14, 20))
            rows = []
            for slot in selected:
                _, window, sheet = current[slot]
                if turnover:
                    window = rng.randrange(40, 115, 5)
                    sheet = slot % scenes + rng.randrange(2) * scenes
                else:
                    window = max(25, window + rng.choice((-5, 5)))
                    if rng.randrange(5) == 0:
                        sheet = (sheet + scenes) % len(sheets)
                current[slot] = (slot, window, sheet)
                rows.append(current[slot])
            frames.append(tuple(rows))
        return (6, sheets), tuple(frames)

    return {"local": proposals(False), "turnover": proposals(True)}
