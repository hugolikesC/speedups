"""Proof gallery labels and locate references to other exhibits."""

import random
import re


_SEE = r"\bSee (?:also )?(EX-[0-9]{4})\b"
_EDITIONS = ("studio", "family")
_STUDIO = (
    "The second layer of ink sits slightly to the left of the first.",
    "A narrow border shows the edge of the printing block.",
    "The pattern repeats with a quarter turn in each row.",
    "The lighter areas show the paper through a thin layer of ink.",
)
_FAMILY = (
    "Which shape can you find in every row?",
    "How many colours meet in the middle?",
    "Imagine turning the print upside down. What would change?",
    "Can you trace the pattern from one edge to the other?",
)


def label():
    return "Proof gallery labels and highlight exhibit references"


def _draft(rng, edition, code, codes):
    text = rng.choice(_FAMILY if edition == "family" else _STUDIO)
    for target in rng.sample(codes, rng.choice((0, 1, 1, 2))):
        if target != code:
            text += rng.choice((" See ", "\nSee also ", "  See\t")) + target + "."
    return text


def _sessions(rng, setup, rooms, codes, turnover):
    fields = dict(setup)
    frames = []
    for step in range(16):
        if turnover or step % 4 == 0:
            galleries = rng.sample(tuple(rooms), 6)
            panels = tuple(p for gallery in galleries for p in rooms[gallery])

        edits = {}
        if step:
            # A layout preview replaces a whole selection of displays.
            if turnover or step % 4 == 0:
                moves = panels if turnover else (rng.choice(panels),)
                for panel in moves:
                    gallery, _ = fields[panel]
                    edits[panel] = (gallery, rng.choice(codes))
            if turnover or step % 5 == 0:
                for gallery in rng.sample(galleries, 2 if turnover else 1):
                    edits[gallery] = "family" if fields[gallery] == "studio" else "studio"

            for panel in rng.sample(panels, 8 if turnover else 1):
                gallery, code = edits.get(panel, fields[panel])
                edition = edits.get(gallery, fields[gallery])
                edits[edition + "/" + code] = _draft(rng, edition, code, codes)
            fields.update(edits)
        frames.append((panels, tuple(edits.items())))
    return setup, tuple(frames)


def inputs(seed):
    rng = random.Random(seed)
    codes = tuple(f"EX-{i:04d}" for i in range(1, 97))
    colours = "Indigo Ochre Rose Jade Slate Violet Amber Coral".split()
    motifs = "Arches Stars Squares Fans Waves Rings Tiles Spirals Lines Dots Nets Grids".split()
    titles = [colour + " " + motif for colour in colours for motif in motifs]
    rng.shuffle(titles)
    fields = dict(zip(codes, titles))
    for code in codes:
        for edition in _EDITIONS:
            fields[edition + "/" + code] = _draft(rng, edition, code, codes)

    rooms = {}
    for gallery in ("North", "East", "South", "West", "Atrium", "Balcony", "Annex", "Arcade"):
        fields[gallery] = rng.choice(_EDITIONS)
        rooms[gallery] = tuple(f"{gallery}-{i}" for i in range(1, 9))
        for panel in rooms[gallery]:
            fields[panel] = (gallery, rng.choice(codes))
    setup = tuple(fields.items())
    return {
        "local": _sessions(rng, setup, rooms, codes, False),
        "turnover": _sessions(rng, setup, rooms, codes, True),
    }


def _select(panel, read):
    gallery, code = read(panel)
    edition = read(gallery)
    return code, read(code), read(edition + "/" + code)


def _clean(parts):
    code, title, caption = parts
    return code, " ".join(title.split()), " ".join(caption.split())


def _render(parts):
    code, title, caption = parts
    heading = f"{code} · {title}"
    return heading + "\n" + caption if caption else heading


def direct(payload):
    setup, frames = payload
    fields = dict(setup)
    pattern = re.compile(_SEE)
    replies = []
    for panels, edits in frames:
        fields.update(edits)
        rows = []
        for panel in panels:
            gallery, code = fields[panel]
            caption = fields[fields[gallery] + "/" + code]
            text = _render(_clean((code, fields[code], caption)))
            links = tuple((m[1], m.span(1)) for m in pattern.finditer(text))
            rows.append((panel, text, links))
        replies.append(tuple(rows))
    return tuple(replies)


def integrated(engine, payload):
    setup, frames = payload
    proofs = engine.watch(_select, dict(setup)).then(_clean).then(_render)
    search = engine.search(_SEE)
    replies = []
    for panels, edits in frames:
        texts = proofs.apply(panels, dict(edits))
        matches = search.apply(texts)
        rows = []
        for panel, text, hits in zip(panels, texts, matches):
            links = tuple((hit.values[1], hit.spans[1]) for hit in hits)
            rows.append((panel, text, links))
        replies.append(tuple(rows))
    return tuple(replies)
