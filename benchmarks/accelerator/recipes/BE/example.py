"""Choose three gallery labels for a short trail about making prints."""

from random import Random
import re


_DISPLAY = r"(?m)^DISPLAY ([A-Z]{2}-[0-9]{4}) \| ([^|\r\n]+) \| ([^|\r\n]+)$"
_STOPS = 3
_METHODS = frozenset(("etching", "engraving", "woodcut", "linocut", "screenprint"))
_TOOLS = frozenset(("block", "plate", "press", "roller", "screen", "stencil"))
_MATERIALS = frozenset(("cloth", "ink", "paper", "silk"))


def label():
    return "Find gallery labels for a printmaking trail"


def _evidence(text):
    words = text.casefold().split()
    terms = {word.strip(".,!?()") for word in words}
    return (not terms.isdisjoint(_METHODS), not terms.isdisjoint(_TOOLS),
            not terms.isdisjoint(_MATERIALS), len(words))


def _priority(evidence):
    method, tool, material, words = evidence
    return 8 * method + 4 * tool + 2 * material + (words <= 20)


def direct(payload):
    scan = re.compile(_DISPLAY).finditer
    replies = []
    for sheets in payload:
        matches = [(i, m) for i, sheet in enumerate(sheets) for m in scan(sheet)]
        best = sorted(matches, key=lambda pair: _priority(_evidence(pair[1][3])),
                      reverse=True)[:_STOPS]
        replies.append(tuple((i, *m.span(3), m[1], m[2]) for i, m in best))
    return tuple(replies)


def integrated(engine, payload):
    search = engine.search(_DISPLAY)
    shortlist = engine.map(_evidence).then(_priority).top(_STOPS)
    replies = []
    for sheets in payload:
        rows = search.apply(sheets)
        matches = [(i, hit) for i, row in enumerate(rows) for hit in row]
        positions = shortlist.apply(tuple(hit.values[3] for _, hit in matches))
        best = (matches[p] for p in positions)
        replies.append(tuple((i, *hit.spans[3], hit.values[1], hit.values[2])
                             for i, hit in best))
    return tuple(replies)


_GALLERIES = (("EA", "East hall"), ("WC", "West court"),
              ("NS", "North studio"), ("SA", "South arcade"))
_OBJECTS = (
    ("Woodcut", "In this woodcut a carved block transfers ink to paper."),
    ("Etching", "The fine lines in this etching hold ink on a copper plate."),
    ("Screenprint", "A stencil on the screen kept parts of this screenprint free of ink."),
    ("Engraving", "Look closely at the lines cut into the plate for this engraving."),
    ("Linocut", "Two colours of ink overlap in this linocut."),
    ("Border sketch", "A pencil line on paper outlines each shape."),
    ("Tile", "Glaze pools in the carved lines of this tile."),
    ("Weaving", "A narrow band of silk runs through the cloth."),
    ("Painted panel", "A stencil helped repeat this shape across the panel."),
    ("Mosaic", "Small glass squares form a repeating pattern."),
)
_COLOURS = ("amber", "blue", "green", "gold", "indigo", "orange", "red", "violet")
_MOTIFS = ("arches", "circles", "diamonds", "dots", "rings", "stars", "waves")
_PROMPTS = (
    "Follow the {} along the edge.",
    "Compare the two rows of {} near the centre.",
    "Look for a break in the row of {}.",
    "Can you find the smallest of the {}?",
    "Count the {}.",
    "Notice how the {} change size from one side to the other.",
)


def _collection(rng, start):
    galleries = []
    for code, _ in _GALLERIES:
        cards = []
        for number in range(start, start + 10):
            kind, lead = rng.choice(_OBJECTS)
            motif = rng.choice(_COLOURS) + " " + rng.choice(_MOTIFS)
            title = kind + " — " + motif
            cards.append((f"{code}-{number:04d}", title, lead, motif, rng.choice(_PROMPTS)))
        galleries.append(cards)
    return galleries


def _sheets(galleries):
    sheets = []
    for (_, name), cards in zip(_GALLERIES, galleries):
        lines = [name]
        for slot, (code, title, lead, motif, prompt) in enumerate(cards):
            status = "DISPLAY" if slot < 8 else "RESERVE"
            lines.append(f"{status} {code} | {title} | {lead} {prompt.format(motif)}")
        sheets.append("\n".join(lines) + "\n")
    return tuple(sheets)


def _revise(rng, galleries):
    cards = rng.choice(galleries)
    slot = rng.randrange(8)
    action = rng.randrange(3)
    if action == 0:
        # Rotate a reserve object onto the gallery floor.
        spare = rng.randrange(8, 10)
        cards[slot], cards[spare] = cards[spare], cards[slot]
    elif action == 1:
        # Move one exhibit in the walking order.
        cards.insert((slot + rng.randrange(1, 8)) % 8, cards.pop(slot))
    else:
        # Rewrite the last sentence without changing the exhibit.
        card = cards[slot]
        prompt = rng.choice(tuple(p for p in _PROMPTS if p != card[-1]))
        cards[slot] = (*card[:-1], prompt)


def inputs(seed):
    rng = Random(seed)
    galleries = _collection(rng, rng.randrange(1000, 9000))
    local = [_sheets(galleries)]
    for _ in range(15):
        _revise(rng, galleries)
        local.append(_sheets(galleries))
    start = rng.randrange(1000, 9000)
    turnover = tuple(_sheets(_collection(rng, start + 10 * i)) for i in range(16))
    return {"local": tuple(local), "turnover": turnover}
