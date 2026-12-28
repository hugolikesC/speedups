"""Select the longest station and platform labels for a proof sheet."""

from functools import cache
from random import Random


_STATIONS = (
    "ASH END", "BRICK YARD", "CHALK QUAY", "DEEP CUT", "ELM BANK",
    "FIR PARK", "GLASS WORKS", "HILL TOP", "IVY LANE", "LOW MILL",
    "MERE WEST", "NORTH DOCK", "OAK RIDGE", "PINE FOLD", "RED FELL",
    "SOUTH WEIR", "UPPER MERE", "WEST MARKET",
)
_PLATFORMS = ("1", "2", "3", "1A", "BAY 1")
# Horizontal advance in dots, including letter spacing.
_ADVANCE = bytes(2 if chr(c) in " I1" else 6 if chr(c) in "MW" else 4
                 for c in range(256))


def label():
    return "Model railway timetable proof sheet"


def _card(slot, offset, labels):
    hour, minute = divmod(480 + 2 * slot + offset, 60)
    return (f"T{100 + slot}", f"{hour:02d}{minute:02d}", labels)


def _schedule(rng, turnover):
    def pair():
        return rng.choice(_STATIONS), rng.choice(_PLATFORMS)

    cards = [_card(i, 0, pair()) for i in range(320)]
    setup = (8, tuple(cards))
    frames = []
    for _ in range(20):
        size = rng.randint(120, 160) if turnover else rng.randint(10, 16)
        edits = []
        for slot in rng.sample(range(len(cards)), size):
            labels = cards[slot][2]
            if turnover or rng.randrange(8) == 0:
                labels = pair()
            elif rng.randrange(3) == 0:
                labels = (labels[0], rng.choice(_PLATFORMS))
            cards[slot] = _card(slot, rng.randint(-6, 6), labels)
            edits.append((slot, cards[slot]))
        frames.append(tuple(edits))
    return setup, tuple(frames)


def inputs(seed):
    rng = Random(seed)
    return {"local": _schedule(rng, False), "turnover": _schedule(rng, True)}


def _width(labels):
    station, platform = labels
    return sum((station + "   " + platform).encode("ascii").translate(_ADVANCE))


def _proof(winners, widths, cards):
    return tuple((i, widths[i], cards[i]) for i in winners)


def direct(payload):
    (k, initial), frames = payload
    cards = list(initial)
    measure = cache(_width)
    widths = [measure(card[2]) for card in initial]
    slots = range(len(cards))
    winners = None
    replies = []
    for edits in frames:
        for slot, card in edits:
            cards[slot] = card
            width = measure(card[2])
            if width != widths[slot]:
                widths[slot] = width
                winners = None
        if winners is None:
            winners = sorted(slots, key=widths.__getitem__, reverse=True)[:k]
        replies.append(_proof(winners, widths, cards))
    return tuple(replies)


def integrated(engine, payload):
    (k, initial), frames = payload
    measure = engine.map(lambda card: _width(card[2]), key=lambda card: card[2])
    scores = measure.apply(initial)
    ranking = engine.rank(scores, k)
    cards = list(initial)
    widths = list(scores)
    replies = []
    for edits in frames:
        new_widths = measure.apply(tuple(card for _, card in edits))
        replacements = []
        for (slot, card), width in zip(edits, new_widths):
            cards[slot] = card
            if width != widths[slot]:
                widths[slot] = width
                replacements.append((slot, width))
        winners = ranking.apply(tuple(replacements))
        replies.append(_proof(winners, widths, cards))
    return tuple(replies)
