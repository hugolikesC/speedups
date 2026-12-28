"""Pack an ordered picking list onto trays and roll carts."""

from random import Random


def label():
    return ("Compare standard roll carts for routes with different height limits",
            "Fit assorted cartons to a mixed fleet of individually measured carts")


def cases(seed):
    rng = Random(seed)

    def draw(n):
        return int(n * rng.random())

    # A picking list often asks for several of the same carton in succession.
    sizes = (95, 125, 150, 180, 215, 255, 310)
    boxes = []
    for _ in range(48):
        size = sizes[draw(len(sizes))]
        boxes.extend([size] * (1 + draw(3)))
    pitch = 190 + 10 * draw(6)
    spans = (620, 750, 840, 960, 1080, 1220)
    routes = tuple(1000 + 140 * i + draw(100) for i in range(6))
    options = tuple((span, height) for height in routes for span in spans)
    ordinary = ('pages', (pitch, tuple(boxes)), options)

    # One-off measurements of usable space inside refurbished frames.
    pitch = 210 + 10 * draw(6)
    boxes = tuple(120 + draw(361) for _ in range(80 + draw(17)))
    options = tuple((520 + draw(671), 840 + draw(951)) for _ in range(32))
    adverse = ('pages', (pitch, boxes), options)
    return {'ordinary': ordinary, 'adverse': adverse}


def _trays(boxes, span):
    ends = []
    free = span
    for i, width in enumerate(boxes):
        if width > free and i:
            ends.append(i)
            free = span
        free -= width
    if boxes:
        ends.append(len(boxes))
    return tuple(ends)


def special(payload):
    """Separate horizontal packing from vertical grouping."""
    op, (pitch, boxes), requests = payload
    if op != 'pages':
        raise ValueError(op)
    by_span = {}
    answers = []
    for span, height in requests:
        plan = by_span.get(span)
        if plan is None:
            plan = _trays(boxes, span), {}
            by_span[span] = plan
        ends, by_count = plan
        tiers = max(1, height // pitch)
        carts = by_count.get(tiers)
        if carts is None:
            carts = tuple(ends[i:i + tiers] for i in range(0, len(ends), tiers))
            by_count[tiers] = carts
        answers.append(carts)
    return tuple(answers)
