"""Choose the museum display captions most in need of shortening."""

from itertools import chain
from random import Random


_QUEUE = 4
_SCENES = (
    ("Night ferry", "The ferry leaves a trail of light between two dark piers."),
    ("Mountain line", "A red train crosses a stone viaduct high above a bend in the river."),
    ("Market day", "Striped awnings fill the square."),
    ("Winter tram", "A tram follows a single line of tracks through the snow."),
    ("Summer beach", "The shore is drawn as a broad arc of yellow sand."),
    ("Canal bridge", "Two boats pass under the raised bridge as a crowd gathers on the bank."),
)
_DESIGN = (
    "The town name runs along the lower edge.",
    "The lettering follows the curve of the frame.",
    "A narrow white border separates the picture from the large block of type below.",
    "The title is set in blue.",
)
_DETAIL = (
    None,
    "An earlier proof shows a different border.",
    "A second printing added the departure times in small type below the image.",
    "The printer used the same blocks for a smaller version sold as a postcard.",
    "The original sketch shows the scene from the opposite side. Only the outlines "
    "of the buildings survived the change of viewpoint.",
)
_LOCAL = (
    "Compare the lettering with the print in the next case.",
    "The enlarged detail above shows how the colours overlap at the edge of the print.",
)


def label():
    return "Museum gallery caption proof queue"


def _layout(text):
    """Word counts on successive body lines, with a separate heading."""
    counts = []
    used = words = 0
    for word in text.partition("\n")[2].split():
        if used + len(word) > 32:
            counts.append(words)
            used = words = 0
        used += len(word) + 1  # include the space before the next word
        words += 1
    if words:
        counts.append(words)
    return tuple(counts)


def _hidden(counts):
    return sum(counts[4:])


def direct(payload):
    (catalogue, galleries, displays), frames = payload
    records, styles, cards = list(catalogue), list(galleries), list(displays)
    out = []
    for revisions, policies, placements, walk in frames:
        for i, record in revisions:
            records[i] = record
        for i, style in policies:
            styles[i] = style
        for i, card in placements:
            cards[i] = card

        labels = []
        scores = {}
        for display in walk:
            exhibit, gallery, local = cards[display]
            title, body, extra = records[exhibit]
            if local is not None:
                body = local
            elif styles[gallery] and extra is not None:
                body = body + " " + extra
            text = title + "\n" + body
            labels.append(text)
            if text not in scores:
                scores[text] = _hidden(_layout(text))
        best = sorted(range(len(walk)), key=lambda i: scores[labels[i]], reverse=True)
        out.append(tuple((walk[i], labels[i]) for i in best[:_QUEUE]))
    return tuple(out)


def integrated(engine, payload):
    (catalogue, galleries, displays), frames = payload
    n = len(catalogue)
    gallery_base = 3 * n
    card_base = gallery_base + len(galleries)
    initial = tuple(chain(chain.from_iterable(catalogue), galleries,
                          chain.from_iterable(displays)))

    def compute(q, read, ask):
        if q < n:
            return read(3 * q) + "\n" + read(3 * q + 1)
        if q < 2 * n:
            exhibit = q - n
            brief = ask(exhibit)
            extra = read(3 * exhibit + 2)
            return brief if extra is None else brief + " " + extra
        card = card_base + 3 * (q - 2 * n)
        exhibit = read(card)
        local = read(card + 2)
        if local is not None:
            return read(3 * exhibit) + "\n" + local
        gallery = read(card + 1)
        return ask(exhibit + n * read(gallery_base + gallery))

    captions = engine.queries(initial, 2 * n + len(displays), compute)
    queue = engine.map(_layout).then(_hidden).top(_QUEUE)
    out = []
    for revisions, policies, placements, walk in frames:
        edits = {gallery_base + i: style for i, style in policies}
        for i, record in revisions:
            for j, value in enumerate(record):
                edits[3 * i + j] = value
        for i, card in placements:
            for j, value in enumerate(card):
                edits[card_base + 3 * i + j] = value
        labels = captions.apply(edits, tuple(2 * n + i for i in walk))
        best = queue.apply(labels)
        out.append(tuple((walk[i], labels[i]) for i in best))
    return tuple(out)


def _stream(pick, rotation):
    def entry(i):
        name, scene = _SCENES[i % len(_SCENES)]
        title = f"{name} - print {i + 1}"
        return title, scene + " " + _DESIGN[pick(len(_DESIGN))], _DETAIL[pick(len(_DETAIL))]

    def placement(i):
        local = _LOCAL[pick(len(_LOCAL))] if pick(12) == 0 else None
        return pick(48), i // 12, local

    styles = [1, 0, 1, 0, 1, 1, 0, 1]
    setup = (tuple(entry(i) for i in range(48)), tuple(styles),
             tuple(placement(i) for i in range(96)))
    frames = []
    for step in range(16):
        revisions, policies, placements = [], [], []
        if step:
            first = pick(48)
            for j in range(12 if rotation else 1):
                i = (first + j) % 48
                revisions.append((i, entry(i)))
            if rotation or step % 5 == 0:
                g = pick(8)
                styles[g] = 1 - styles[g]
                policies.append((g, styles[g]))
            if rotation or step % 3 == 0:
                start = 12 * pick(8) if rotation else pick(96)
                for j in range(48 if rotation else 1):
                    i = (start + j) % 96
                    placements.append((i, placement(i)))
        first_gallery = pick(8) if rotation else 0
        walk = tuple((12 * first_gallery + j) % 96 for j in range(96))
        frames.append((tuple(revisions), tuple(policies), tuple(placements), walk))
    return setup, tuple(frames)


def inputs(seed):
    rng = Random(seed)

    def pick(n):
        return int(rng.random() * n)

    return {"local": _stream(pick, False), "turnover": _stream(pick, True)}
