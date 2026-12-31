"""Generate a fictional library's acquisitions catalogue and literal searches."""

from random import Random


SECTIONS = (
    (b"Nature", (b"Ferns", b"Owls", b"Corals", b"Trees", b"Wildflowers", b"Reefs")),
    (b"Craft", (b"Looms", b"Tiles", b"Patterns", b"Mosaics", b"Quilts", b"Knots")),
    (b"Travel", (b"Harbours", b"Islands", b"Trails", b"Canals", b"Markets", b"Bridges")),
    (b"Science", (b"Stars", b"Magnets", b"Crystals", b"Planets", b"Waves", b"Clouds")),
    (b"History", (b"Castles", b"Coins", b"Maps", b"Letters", b"Voyages", b"Ruins")),
)
LEADS = (b"Exploring", b"Discovering", b"Hidden", b"An Atlas of", b"A Guide to",
         b"The World of", b"A History of", b"Notes on", b"Sketches of")
PRESSES = (b"Windcup Press", b"Rippleleaf", b"Marble Kite", b"Blue Thimble",
           b"Larkspur Ink", b"Pennant House", b"Ember Quill")


def _title(rng, topics):
    return rng.choice(LEADS) + b" " + rng.choice(topics)


def generate(seed, n, q):
    if n < 1 or q < 0:
        raise ValueError("Expected a positive byte length and nonnegative request count")
    rng = Random(seed)
    focus = rng.choice(SECTIONS)
    accession = rng.randrange(100000, 900000)
    data = bytearray()
    shipments = []
    while len(data) < n:
        start = len(data)
        section = rng.choice(SECTIONS) if rng.randrange(3) else focus
        name, topics = section
        press = rng.choice(PRESSES)
        for _ in range(rng.randrange(5, 17)):
            line = b"%s\t%s\t%s\t%06d\n" % (name, _title(rng, topics), press, accession)
            data.extend(line[:n - len(data)])
            accession += 1
            if len(data) == n:
                break
        shipments.append((start, len(data), section, press))

    requests = []
    for _ in range(q):
        index = rng.randrange(len(shipments))
        l, r, (name, topics), press = shipments[index]
        scope = rng.randrange(6)
        if scope == 0:
            l, r = 0, n
        elif scope <= 2:
            earlier = max(0, index - rng.randrange(1, 5))
            l = shipments[earlier][0]

        # Search terms come from the catalogue vocabulary, even for missing titles.
        kind = rng.randrange(5)
        if kind == 0:
            word = name + b"\t"
        elif kind == 1:
            word = b"\t" + press + b"\t"
        elif kind == 2:
            word = _title(rng, topics)
        else:
            word = rng.choice(topics)
        requests.append((l, r, word))
    return bytes(data), tuple(requests)
