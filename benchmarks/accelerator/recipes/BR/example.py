"""Plan preview tiles for the most frequently referenced background layers."""

from collections import Counter
from random import Random


_SKY = ("sky", "clouds", "haze")
_SETS = (
    ("water", "pier", "boats", "crane", "buoys", "dock_rail", "boathouse"),
    ("roofs", "chimneys", "spire", "gables", "balcony", "tiles", "skylight"),
    ("paving", "fountain", "arches", "awnings", "windows", "stalls", "signs"),
    ("dunes", "cliffs", "path", "sea", "rocks", "foam", "lookout"),
)
LAYERS = _SKY + _SETS[0] + _SETS[1] + _SETS[2] + _SETS[3]
_SIZES = ((1920, 1080), (3840, 2160), (4096, 1716), (6144, 2592))
_SLOTS = 6


def label():
    return "Animation background preview queue"


def _shot(draw, number, palette):
    layers = list(palette)
    if number != 1:  # The opening wide shot establishes the whole set.
        for _ in range(2 + draw(4)):
            layers.pop(draw(len(layers)))
    stack = ",".join(layers)
    return f"SH{number:03d} {12 + draw(109)}f [{stack}]\n".encode("ascii")


def _stream(draw, turnover):
    fields = {"tile": 512}
    for name in LAYERS:
        fields[name] = (1, *_SIZES[draw(len(_SIZES))]) if draw(8) else None
        fields["preview_" + name] = draw(2) if fields[name] else 0
    initial = tuple(fields.items())
    location = draw(len(_SETS))
    frames = []
    for step in range(18):
        if step == 0 or turnover:
            if step:
                location = (location + 1 + draw(len(_SETS) - 1)) % len(_SETS)
            palette = _SKY + _SETS[location]
            shots = [_shot(draw, i + 1, palette) for i in range(80 + draw(21))]
        elif step % 4:
            first = 1 + draw(len(shots) - 3)
            for i in range(first, first + 1 + draw(3)):
                shots[i] = _shot(draw, i + 1, palette)

        edits = {}
        if step:
            names = list(palette)
            for _ in range(4 if turnover else 1):
                name = names.pop(draw(len(names)))
                art = fields[name]
                preview = "preview_" + name
                if art and fields[preview] != art[0] and draw(4):
                    edits[preview] = art[0]  # Preview finished.
                elif art and draw(6) == 0:
                    edits[name] = None       # Approval withdrawn.
                else:
                    edits[name] = (step + 1, *_SIZES[draw(len(_SIZES))])
            if draw(10) == 0:
                edits["tile"] = 256 if fields["tile"] == 512 else 512
            fields.update(edits)
        frames.append((b"".join(shots), tuple(edits.items())))
    return initial, tuple(frames)


def inputs(seed):
    rng = Random(seed)

    def draw(n):
        return int(rng.random() * n)

    return {"local": _stream(draw, False), "turnover": _stream(draw, True)}


def _request(layer_id, read):
    name = LAYERS[layer_id]
    art = read(name)
    if art is None:
        return None
    revision, width, height = art
    if read("preview_" + name) == revision:
        return ()
    return width, height, read("tile")


def _plan(request):
    if request is None:
        return "hold", 0, 0
    if not request:
        return "ready", 0, 0
    width, height, side = request
    return "render", (width + side - 1) // side, (height + side - 1) // side


def direct(payload):
    initial, frames = payload
    fields = dict(initial)
    read = fields.__getitem__
    words = tuple(name.encode("ascii") for name in LAYERS)
    allowed = b"abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ_0123456789"
    split = bytes(i if i in allowed else 32 for i in range(256))
    replies = []
    for document, edits in frames:
        fields.update(edits)
        counts = Counter(document.translate(split).split())
        ids = sorted(range(len(words)), key=lambda i: counts.get(words[i], 0),
                     reverse=True)[:_SLOTS]
        replies.append(tuple((LAYERS[i], _plan(_request(i, read))) for i in ids))
    return tuple(replies)


def integrated(engine, payload):
    initial, frames = payload
    words = tuple(name.encode("ascii") for name in LAYERS)
    leaders = engine.words(words, _SLOTS)
    queue = engine.watch(_request, dict(initial)).then(_plan)
    replies = []
    for document, edits in frames:
        ids = leaders.apply(document)
        plans = queue.apply(ids, dict(edits))
        replies.append(tuple(zip(map(LAYERS.__getitem__, ids), plans)))
    return tuple(replies)
