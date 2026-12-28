"""Plan a print run and allocate display space along a garden trail."""

import random


def label():
    return "Garden exhibit sign printing and display space"


def inputs(seed):
    rng = random.Random(seed)
    openings = ("A Walk through", "Discover", "Scenes from", "Colours of",
                "An Afternoon in", "A Closer Look at", "Exploring", "Beyond")
    places = ("the Arches", "the Old Orchard", "the Courtyard", "the Pond",
              "the Walled Garden", "the South Terrace", "the Stone Steps",
              "the Meadow", "the Fountains", "the Woodland Walk")
    styles = ("Silver", "Golden", "Summer", "Autumn", "Scarlet and Gold",
              "White", "Shades of Blue", "Midnight", "Copper", "Ruby Red")
    collections = ("Ferns", "Roses", "Lilies", "Bells", "Daisies", "Irises",
                   "Climbing Roses", "Wildflowers", "Ornamental Grasses")

    def banner():
        return rng.choice(openings) + " " + rng.choice(places)

    def title():
        return rng.choice(styles) + " " + rng.choice(collections)

    trails, bays = 24, 160
    setup = (tuple(banner() for _ in range(trails)),
             tuple(title() for _ in range(bays)),
             tuple(rng.randrange(trails) for _ in range(bays)), 16)

    def drafts(headings, exhibits, moves):
        frames = [((), (), ())]
        for _ in range(15):
            frames.append((
                tuple((i, banner()) for i in rng.sample(range(trails), headings)),
                tuple((i, title()) for i in rng.sample(range(bays), exhibits)),
                tuple((i, rng.randrange(trails)) for i in rng.sample(range(bays), moves)),
            ))
        return setup, tuple(frames)

    return {"local": drafts(1, 6, 5), "turnover": drafts(15, 104, 104)}


def _wrap(text):
    """Balance the two heading lines, preferring an earlier break on ties."""
    middle = len(text) // 2
    left = text.rfind(" ", 0, middle)
    right = text.find(" ", middle)
    if left < 0 or (right >= 0 and len(text) - right - 1 > left):
        left = right
    if left < 0:
        return text
    return text[:left] + "\n" + text[left + 1:]


def _board(columns):
    # Two centimetres per character and two per side, cut in 10 cm steps.
    return ((2 * columns + 4 + 9) // 10) * 10


def _panel(copy):
    return _board(max(map(len, copy.split("\n"))))


def _pots(panel):
    return (150 - panel) // 20


def direct(payload):
    (banners, titles, trails, k), frames = payload
    banners, titles, trails = list(banners), list(titles), list(trails)
    replies = []
    for edits in frames:
        for table, changes in zip((banners, titles, trails), edits):
            for index, value in changes:
                table[index] = value

        # Measure each shared heading once. Assemble only the winning signs.
        headings = list(map(_wrap, banners))
        widths = [max(map(len, text.split("\n"))) for text in headings]
        panels = [_board(max(widths[t], len(name))) for t, name in zip(trails, titles)]
        spaces = list(map(_pots, panels))
        order = sorted(range(len(titles)), key=spaces.__getitem__, reverse=True)
        replies.append(tuple((i, headings[trails[i]] + "\n" + titles[i],
                              panels[i], spaces[i]) for i in order[:k]))
    return tuple(replies)


def integrated(engine, payload):
    (banners, titles, trails, k), frames = payload
    first_bay = len(banners)
    first_trail_id = first_bay + len(titles)

    def compute(q, read, ask):
        if q < first_bay:
            return _wrap(read(q))
        bay = q - first_bay
        heading = ask(read(first_trail_id + bay))
        return heading + "\n" + read(q)

    signs = engine.queries(banners + titles + trails, first_trail_id, compute)
    requests = tuple(range(first_bay, first_trail_id))
    rank = engine.map(_panel).then(_pots).top(k)
    replies = []
    for heading_edits, title_edits, moves in frames:
        edits = dict(heading_edits)
        edits.update((first_bay + i, name) for i, name in title_edits)
        edits.update((first_trail_id + i, trail) for i, trail in moves)
        copies = signs.apply(edits, requests)
        winners = rank.apply(copies)
        result = []
        for i in winners:
            panel = _panel(copies[i])
            result.append((i, copies[i], panel, _pots(panel)))
        replies.append(tuple(result))
    return tuple(replies)
