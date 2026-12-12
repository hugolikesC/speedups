"""Synthetic catalogue plurals and dictionary cards for editorial previews."""
from random import Random
from types import MappingProxyType


COLOURS = (
    "black", "blue", "bronze", "brown", "burgundy", "charcoal", "copper",
    "cream", "crimson", "cyan", "gold", "graphite", "green", "grey",
    "indigo", "ivory", "khaki", "lemon", "lilac", "lime", "magenta",
    "maroon", "mint", "navy", "ochre", "olive", "orange", "peach",
    "pink", "plum", "red", "silver", "teal", "violet", "white", "yellow",
)
NOUNS = (
    "arch", "badge", "bell", "box", "brush", "button", "canopy", "compass",
    "dish", "dolly", "flag", "fox", "goose", "key", "latch", "leaf", "marker",
    "mouse", "patch", "pouch", "pulley", "ribbon", "stone", "token", "tray",
    "trophy", "watch", "wheel",
)
IRREGULAR = MappingProxyType({"goose": "geese", "leaf": "leaves", "mouse": "mice"})


def plural(term):
    """Plural label for this catalogue's controlled vocabulary."""
    colour, _, noun = term.partition(" ")
    if colour not in COLOURS or noun not in NOUNS:
        return None
    if noun in IRREGULAR:
        return colour + " " + IRREGULAR[noun]
    if noun.endswith(("s", "x", "ch", "sh")):
        return term + "es"
    if noun.endswith("y") and noun[-2] not in "aeiou":
        return term[:-1] + "ies"
    return term + "s"


def _proofs(rng):
    pages = []
    for colour in COLOURS:
        available = rng.sample(NOUNS, rng.randint(18, len(NOUNS)))
        pages.append([f"{colour} {noun}" for noun in sorted(available)])
    return pages


MOTIFS = MappingProxyType({
    "arc": "a curve between two guide marks",
    "fan": "ribs spreading from one point",
    "fern": "paired leaves on a slender stem",
    "flame": "a tapering shape with a curled tip",
    "knot": "a line woven over and under itself",
    "net": "rows of open diamonds",
    "ripple": "three rings with a common centre",
    "shell": "ridges rising from a curved base",
    "spiral": "a line winding out from the centre",
    "star": "eight rays of equal length",
    "wave": "a row of crests and troughs",
    "wheel": "a rim joined to a hub by spokes",
})

# Each form supplies a description, a usage note and a related form.
FORMS = MappingProxyType({
    "band": ("A narrow strip", "Repeat the pattern along its length.", "border"),
    "border": ("An edging for a panel", "Turn the design at each corner.", "band"),
    "disc": ("A round inlay", "Leave a clear rim around the design.", "tile"),
    "frieze": ("A row of panels", "Match the pattern at each seam.", "panel"),
    "panel": ("A rectangular field", "Centre the design between the edges.", "frieze"),
    "stamp": ("A printing block", "Carve the pattern in reverse.", "stencil"),
    "stencil": ("A cut sheet", "Use thin bridges to hold the sheet together.", "stamp"),
    "tile": ("A square inlay", "Align the pattern with the tile edges.", "disc"),
})


def gloss(term):
    """Format a craft dictionary card for a 36-column proof."""
    motif, _, form = term.partition(" ")
    if motif not in MOTIFS or form not in FORMS:
        return None
    description, note, other = FORMS[form]
    text = f"{description} with {MOTIFS[motif]}. {note}"
    lines = [term + " (noun)"]
    line = ""
    for word in text.split():
        if line and len(line) + 1 + len(word) > 36:
            lines.append(line)
            line = ""
        line = line + " " + word if line else word
    lines.extend((line, f"Compare {motif} {other}."))
    return "\n".join(lines)


def _previews(rng):
    chapters = list(MOTIFS)
    rng.shuffle(chapters)
    forms = tuple(FORMS)
    pages = []
    for index, topic in enumerate(chapters):
        review = chapters[max(0, index - 2):index]
        for _ in range(5):
            page = []
            for _ in range(rng.randint(5, 9)):
                motif = rng.choice(review) if review and rng.randrange(4) == 0 else topic
                form = rng.choice(forms)
                page.append(f"{motif} {form}")
                page.append(f"{motif} {FORMS[form][2]}")
            pages.append(page)
    return pages


def cases(seed):
    """Yield two complete streams in a fixed order using local randomness."""
    rng = Random(seed)
    yield "j-item-plurals", plural, _proofs(Random(rng.getrandbits(64)))
    yield "j-gloss-cards", gloss, _previews(Random(rng.getrandbits(64)))
