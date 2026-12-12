"""Synthetic glyph advances and fixed-width print previews."""

from random import Random
from types import MappingProxyType


def _board(rng):
    colours = (
        "Amber", "Blue", "Coral", "Cyan", "Gold", "Green", "Indigo",
        "Lime", "Orange", "Pink", "Red", "Silver", "Teal", "Violet",
    )
    headings = [f"{colour} line {way}" for colour in colours for way in ("east", "west")]
    departures = [(rng.randint(1, 45), bay, title)
                  for bay, title in enumerate(headings, 1)]
    batches = []
    for minutes, bay, title in sorted(departures):
        detail = f"Bay {bay}, next in {minutes} min"
        batches.append(["H" + c for c in title])
        batches.append(["B" + c for c in detail])
    return batches


def _font():
    # Raw design widths in a fictional face with 1024 units per em.
    units = [0] * 128
    for chars, width in (
        ("abcdefghijklmnopqrstuvwxyz", 520),
        ("ABCDEFGHIJKLMNOPQRSTUVWXYZ", 680),
        ("0123456789", 568),
        (" ,", 256),
        ("Iil", 264),
        ("MWmw", 840),
    ):
        for char in chars:
            units[ord(char)] = width
    return tuple(units)


def _print_jobs(rng):
    labels = {}
    for job in range(1, 577):
        colour = rng.choice(("green", "navy", "yellow", "orange", "purple"))
        item = rng.choice(("postcards", "tickets", "flyers", "bookmarks"))
        paper = rng.choice(("matte", "recycled", "glossy", "textured"))
        bundle = rng.choice((10, 20, 25, 50))
        count = rng.randint(2, 20) * bundle
        labels[f"{job:03d}"] = (
            f"Job {job:03d} has {count} {colour} {item} on {paper} paper. "
            f"Pack in sets of {bundle}."
        )

    def sheet(page, style):
        first = page * 24 + 1
        return [f"{style}{i:03d}" for i in range(first, first + 24)]

    batches = [sheet(page, "W") for page in range(24)]
    for page in rng.sample(range(24), 4):
        batches.append(sheet(page, "W"))
        batches.append(sheet(page, "N"))
    return MappingProxyType(labels), batches


def _inputs(seed):
    root = Random(seed)
    board_seed, jobs_seed = root.getrandbits(64), root.getrandbits(64)
    return _board(Random(board_seed)), _print_jobs(Random(jobs_seed))


def cases(seed):
    """Return (name, evaluator, batches) triples in a fixed order."""
    runs, (labels, sheets) = _inputs(seed)
    widths = _font()

    def advance(key):
        if len(key) != 2 or key[0] not in ("H", "B"):
            return None
        code = ord(key[1])
        if code >= len(widths) or not widths[code]:
            return None
        pixels = 21 if key[0] == "H" else 14
        return (widths[code] * pixels * 64 + 512) // 1024

    def wrap(key):
        if len(key) != 4 or key[0] not in ("W", "N"):
            return None
        text = labels.get(key[1:])
        if text is None:
            return None
        limit = 32 if key[0] == "W" else 22
        lines = []
        line = ""
        for word in text.split():
            if line and len(line) + 1 + len(word) <= limit:
                line += " " + word
            else:
                if line:
                    lines.append(line)
                line = word
        lines.append(line)
        return "\n".join(lines)

    return [("g-advances", advance, runs), ("g-proofing", wrap, sheets)]
