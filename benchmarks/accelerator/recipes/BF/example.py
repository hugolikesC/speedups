"""Check which version of each exhibit label will fit its gallery display slot."""

from random import Random


def label():
    return "Choose exhibit labels for timed gallery displays"


def _choose(request, read):
    essay, card, pace, limit = request
    selected = essay
    cost = 60 * read(essay)
    if cost > pace * limit:
        selected = card
        cost = 60 * read(card)
    seconds = (cost + pace - 1) // pace
    return selected, seconds, limit - seconds


def direct(payload):
    setup, frames = payload
    pages = {name: bytearray(text) for name, text in setup}
    counts = {name: len(text.split()) for name, text in setup}
    read = counts.__getitem__
    answers = []
    for edits, requests in frames:
        for name, start, stop, replacement in edits:
            page = pages[name]
            page[start:stop] = replacement
            counts[name] = len(page.split())
        answers.append(tuple(_choose(request, read) for request in requests))
    return tuple(answers)


def integrated(engine, payload):
    setup, frames = payload
    # State 1 means the preceding byte was part of a word.
    inside = bytes(b not in b" \t\n\r\v\f" for b in range(256))
    table = (inside, inside)
    weights = (tuple(inside), (0,) * 256)
    scans = {name: engine.scan(table, weights) for name, _ in setup}
    counts = {name: scans[name].apply(text)[1] for name, text in setup}
    plan = engine.watch(_choose, counts)
    answers = []
    for edits, requests in frames:
        changes = {}
        for name, start, stop, replacement in edits:
            changes[name] = scans[name].edit(start, stop, replacement)[1]
        answers.append(plan.apply(requests, changes))
    return tuple(answers)


# Synthetic catalogue copy for an exhibition of landscape prints.
_NOTES = (
    "Look at the edge of the sky. Thin lines run almost parallel until they reach "
    "the horizon, where the last few strokes fan out. The change in direction draws "
    "the eye back towards the centre of the scene.",
    "The paper came from a small mill near the workshop. Hold a sample from the "
    "study tray up to the light to see the faint lines left by the wire frame "
    "used to lift each sheet from the vat.",
    "The print began as a sketch made outdoors. Back in the studio, the landscape "
    "was traced on a block. Compare the sketch beside the print to see which "
    "shapes were left out when the design was transferred.",
    "The broadest dark areas took several passes with a roller. Tiny pale flecks "
    "show where the textured paper touched less ink. Those flecks make it possible "
    "to distinguish individual impressions from the same edition.",
    "From across the room the foreground appears almost solid. Move closer and "
    "follow the gaps between the marks. Several of the lighter shapes continue "
    "right up to the lower edge of the image.",
    "An early proof in the archive has a narrower border. The printer tried "
    "several positions for the block before settling on the generous margin visible "
    "here. A pencil mark still indicates where the sheet was aligned.",
    "In the first exhibition the prints hung in pairs. Each pair showed a familiar "
    "place at different times of day. This gallery brings the series together in "
    "the order in which the blocks were cut.",
    "The carving tools in the nearby case illustrate how these lines were made. "
    "A narrow blade cuts a precise outline, while a rounded gouge clears the "
    "larger spaces that remain free of ink.",
    "A print reverses the scene carved into the block. Try following the slope "
    "in the distance and compare its direction with the photograph of the block "
    "on the opposite wall. The workshop kept both as teaching material.",
)


def _labels(rng):
    place = rng.choice(("the harbour", "the orchard", "the hill", "the old mill", "the bay"))
    light = rng.choice(("at dawn", "in winter", "under clouds", "in summer", "at dusk"))
    colour = rng.choice(("deep blue", "rust red", "black", "dark brown", "green"))
    card = (f"This hand-printed landscape shows {place} {light}. The printer used "
            f"{colour} ink on cream paper. Notice how a few short strokes near the "
            "horizon suggest the distance between the viewer and the far edge of the scene.")
    essay = "\n\n".join([card] + rng.sample(_NOTES, rng.randint(5, 9)))
    return essay.encode("ascii"), card.encode("ascii")


def _revision(rng, text):
    if rng.randrange(3) == 0:
        start = text.index(b"hand") + 4
        return start, start + 1, b" " if text.startswith(b"-", start) else b"-"
    start = text.index(b"ink on ") + len(b"ink on ")
    stop = text.index(b"paper", start)
    return start, stop, rng.choice((b"", b"ivory ", b"warm white ", b"fine laid "))


def _stream(rng, setup, exhibits, turnover):
    pages = dict(setup)
    frames = []
    for step in range(16):
        edits = []
        if step and turnover:
            for pair in rng.sample(exhibits, 3):
                for name, new in zip(pair, _labels(rng)):
                    edits.append((name, 0, len(pages[name]), new))
                    pages[name] = new
        elif step:
            name = rng.choice(rng.choice(exhibits))
            text = pages[name]
            start, stop, new = _revision(rng, text)
            edits.append((name, start, stop, new))
            pages[name] = text[:start] + new + text[stop:]
        if not step or turnover:
            order = rng.sample(exhibits, len(exhibits))
            displays = ((135, rng.randint(16, 30)), (160, rng.randint(95, 155)))
            requests = tuple((essay, card, pace, limit)
                             for pace, limit in displays for essay, card in order)
        frames.append((tuple(edits), requests))
    return setup, tuple(frames)


def inputs(seed):
    rng = Random(seed)
    exhibits = tuple((f"essay{i}", f"card{i}") for i in range(24))
    setup = tuple(entry for pair in exhibits for entry in zip(pair, _labels(rng)))
    return {"local": _stream(rng, setup, exhibits, False),
            "turnover": _stream(rng, setup, exhibits, True)}
