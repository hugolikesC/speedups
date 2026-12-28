"""Prepare electronic exhibit labels from complete staff catalogue drafts."""

from collections import Counter
from random import Random
from textwrap import wrap


_SERIES = (
    ("Ceramics", "Bowl", "A band of pale slip follows the curve of the rim."),
    ("Glass", "Vase", "The pattern was cut through a thin layer of blue glass."),
    ("Prints", "Woodcut", "The pale shapes show where the block was carved away."),
    ("Textiles", "Rug", "The same motif appears at each corner of the border."),
    ("Metalwork", "Tray", "Small punch marks outline the design in brass."),
    ("Furniture", "Chest", "The maker used contrasting woods for the inlaid panel."),
)
_MOTIFS = (
    "linked rings", "stars", "waves", "ribbons", "diamonds",
    "spirals", "chevrons", "crossed lines", "arches", "fans",
)


def label():
    return "Route museum catalogue highlights to gallery label displays"


def _entry(rng, name, caption, related):
    choices = [code for code in related if code != name]
    links = rng.sample(choices, rng.choice((2, 3)))
    references = ", ".join(f"[{code}]" for code in links)
    return f"{name} | {caption} See also {references}.".encode("ascii")


def _stream(rng, turnover):
    exhibits = tuple(
        (f"{kind.upper()}_{i:02d}", (room, f"{kind} with {motif}. {note}"))
        for room, kind, note in _SERIES
        for i, motif in enumerate(_MOTIFS, 1)
    )
    rooms = tuple(room for room, _, _ in _SERIES)
    screens = {room: (rng.choice((18, 22, 26)), rng.choice((2, 3))) for room in rooms}
    screens["Proof"] = (32, 3)
    setup = (8, exhibits, tuple(screens.items()))
    current = screens.copy()
    captions = {code: text for code, (_, text) in exhibits}
    order = list(captions)
    frames = []
    for revision in range(16):
        if revision == 0 or turnover:
            rng.shuffle(order)
            related = rng.sample(order, 15)
            entries = [_entry(rng, x, captions[x], related) for x in order]
        elif rng.randrange(4):
            line = rng.randrange(len(order))
            code = order[line]
            entries[line] = _entry(rng, code, captions[code], related)

        edits = {}
        if revision:
            for room in rng.sample(rooms, 2 if turnover else rng.choice((0, 0, 1))):
                edits[room] = screens[room] if current[room] is None else None
            if rng.randrange(8) == 0:
                edits["Proof"] = (24, 4) if current["Proof"] == (32, 3) else (32, 3)
        current.update(edits)
        frames.append((b"\n".join(entries), tuple(edits.items())))
    return setup, tuple(frames)


def inputs(seed):
    rng = Random(seed)
    return {"local": _stream(rng, False), "turnover": _stream(rng, True)}


def _route(code, read):
    room, caption = read(code)
    grid = read(room)
    if grid is None:
        room = "Proof"
        grid = read(room)
    return room, grid, caption


def _paginate(request):
    room, (columns, rows), caption = request
    lines = wrap(caption, columns, break_on_hyphens=False)
    pages = tuple(tuple(lines[i:i + rows]) for i in range(0, len(lines), rows))
    return room, pages


def direct(payload):
    (slots, exhibits, screens), frames = payload
    fields = dict(exhibits)
    fields.update(screens)
    read = fields.__getitem__
    names = {code.encode("ascii"): code for code, _ in exhibits}
    alphabet = b"ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789_"
    separators = bytes(i if i in alphabet else 32 for i in range(256))
    replies = []
    for draft, edits in frames:
        fields.update(edits)
        # Whole runs starting with digits cannot match any valid exhibit code.
        counts = Counter(draft.translate(separators).split())
        top = sorted(names, key=counts.__getitem__, reverse=True)[:slots]
        requests = (names[token] for token in top)
        replies.append(tuple((code, _paginate(_route(code, read))) for code in requests))
    return tuple(replies)


def integrated(engine, payload):
    (slots, exhibits, screens), frames = payload
    fields = dict(exhibits)
    fields.update(screens)
    names = tuple(code for code, _ in exhibits)
    vocabulary = tuple(code.encode("ascii") for code in names)
    mentions = engine.words(vocabulary, slots)
    labels = engine.watch(_route, fields).then(_paginate)
    replies = []
    for draft, edits in frames:
        selected = tuple(names[i] for i in mentions.apply(draft))
        deliveries = labels.apply(selected, dict(edits))
        replies.append(tuple(zip(selected, deliveries)))
    return tuple(replies)
