"""Prepare rehearsal change cards and locate crew calls in the finished text."""

import random
import re


_CALL = r"(?<!\w)@([A-Z]{2,8})\(([+-][0-9]{1,3})s\)"
_PIECES = ("garden bench", "window", "market wagon", "café table", "bookcase",
           "screen", "doorway", "lamp post", "counter", "arch", "desk", "mirror")


def label():
    return "Theatre rehearsal change cards and crew calls"


def _select(cue, read):
    version, booked = read(cue)
    return booked, read(version)


def _plan(selected):
    booked, (trials, instructions, extra) = selected
    need = ((max(trials) + 14) // 15) * 15
    return need, booked, instructions, extra if need > booked else ""


def _render(plan):
    need, booked, instructions, extra = plan
    card = f"Change {need}s / slot {booked}s\n{instructions}"
    if need > booked:
        card += f"\nHold {need - booked}s. {extra}"
    return card


def direct(payload):
    setup, frames = payload
    state = dict(setup)
    find = re.compile(_CALL).finditer
    replies = []
    for changes, order in frames:
        state.update(changes)
        rows = []
        for cue in order:
            version, booked = state[cue]
            card = _render(_plan((booked, state[version])))
            calls = tuple((m.span(), m[1], int(m[2])) for m in find(card))
            rows.append((cue, card, calls))
        replies.append(tuple(rows))
    return tuple(replies)


def integrated(engine, payload):
    setup, frames = payload
    cards = engine.watch(_select, dict(setup)).then(_plan).then(_render)
    search = engine.search(_CALL)
    replies = []
    for changes, order in frames:
        texts = cards.apply(order, dict(changes))
        matches = search.apply(texts)
        rows = []
        for cue, card, hits in zip(order, texts, matches):
            calls = tuple((h.spans[0], h.values[1], int(h.values[2])) for h in hits)
            rows.append((cue, card, calls))
        replies.append(tuple(rows))
    return tuple(replies)


def _version(piece, full):
    return ("set " if full else "mark ") + piece


def _booking(rng, piece):
    full = rng.randrange(4) != 0
    slots = (75, 90, 120, 150) if full else (30, 45, 60)
    return _version(piece, full), rng.choice(slots)


def _log(rng, piece, full):
    center = rng.randint(55, 155) if full else rng.randint(18, 55)
    trials = tuple(center + rng.randint(-8, 8) for _ in range(3))
    if full:
        side = rng.choice(("left", "right"))
        note = f"Bring the {piece} from stage {side}."
    else:
        color = rng.choice(("blue", "green", "yellow"))
        note = f"Mark the {piece} with {color} tape."
    if rng.randrange(5):
        note += f" @DECK(-{rng.choice((5, 10, 15, 20))}s)"
    if rng.randrange(3) == 0:
        note += f"\n@LX(+{rng.choice((0, 5, 10))}s) Fade to work lights."
    extra = rng.choice(("Extend blackout. @LX(+0s)", "Hold room tone. @SOUND(-5s)",
                        "Wait for the deck clear call."))
    return trials, note, extra


def _stream(rng, turnover):
    cues = tuple((f"Q{i:02d}", rng.choice(_PIECES)) for i in range(1, 29))
    versions = tuple((piece, full) for piece in _PIECES for full in (False, True))
    setup = tuple((cue, _booking(rng, piece)) for cue, piece in cues)
    setup += tuple((_version(p, full), _log(rng, p, full)) for p, full in versions)
    numbers = tuple(cue for cue, _ in cues)
    frames = []
    for step in range(20):
        changes = ()
        if step:
            if turnover:
                bookings, logs = 18, 12
            else:
                bookings, logs = (0, 1) if step % 4 == 0 else (1, 0)
            changes = tuple((cue, _booking(rng, piece))
                            for cue, piece in rng.sample(cues, bookings))
            changes += tuple((_version(p, full), _log(rng, p, full))
                             for p, full in rng.sample(versions, logs))

        # Repeat a short stretch of scene changes before continuing the run.
        if turnover or step % 5 == 0:
            run = tuple(rng.sample(numbers, rng.randint(24, 28))) if turnover else numbers
            count = rng.randint(2, 5)
            end = rng.randint(count, len(run))
            order = run[:end] + run[end - count:end] + run[end:]
        frames.append((changes, order))
    return setup, tuple(frames)


def inputs(seed):
    rng = random.Random(seed)
    return {"local": _stream(rng, False), "turnover": _stream(rng, True)}
