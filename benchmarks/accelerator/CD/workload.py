"""Compare recent form for the two sides of each scheduled league fixture."""

from random import Random


_POINTS = (0, 1, 3)


def label():
    return "League fixture form comparison"


def _form(code):
    # The least significant base-three digit is the most recent result.
    return (_POINTS[code // 81] + 2 * _POINTS[code // 27 % 3]
            + 3 * _POINTS[code // 9 % 3] + 4 * _POINTS[code // 3 % 3]
            + 5 * _POINTS[code % 3])


def score(item):
    return _form(item >> 8) - _form(item & 255)


def post(value):
    # Eleven positions on a comparison bar. Five is even form.
    return 5 + (value + 4) // 9


def special(payload):
    """Build a byte lookup for the finite pair domain inside this call."""
    _, frames = payload
    totals = [0]
    for weight in range(1, 6):
        steps = (0, weight, 3 * weight)
        totals = [prefix + step for prefix in totals for step in steps]

    # For home points h and away points a, offset 45-h+a gives post(h-a).
    # Pad the row and translation source to allow full 256-byte windows.
    away = bytes(totals) + bytes(256 - len(totals))
    scale = bytes(post(45 - j) for j in range(91)) + bytes(256)
    rows = [away.translate(scale[45 - h:45 - h + 256]) for h in range(46)]
    lookup = b"".join(rows[h] for h in totals)
    convert = lookup.__getitem__
    return tuple(tuple(map(convert, items)) for _, items in frames)


def _play(draw, forms, strengths, fixtures):
    for home, away in fixtures:
        roll = int(draw() * 100)
        if roll < 25:
            outcome = 1
        elif roll < 67 + strengths[home] - strengths[away]:
            outcome = 2
        else:
            outcome = 0
        # Drop the oldest digit and append complementary match results.
        forms[home] = (forms[home] % 81) * 3 + outcome
        forms[away] = (forms[away] % 81) * 3 + 2 - outcome


def _division(draw):
    forms = [0] * 16
    strengths = [int(draw() * 17) for _ in forms]
    circle = list(range(16))
    calendar = []
    # Hold one team fixed and rotate the rest for each round-robin date.
    for date in range(8):
        fixtures = []
        for i in range(8):
            left, right = circle[i], circle[15 - i]
            fixtures.append((left, right) if draw() < 0.5 else (right, left))
        if date < 5:
            _play(draw, forms, strengths, fixtures)
        else:
            calendar.append(fixtures)
        circle.insert(1, circle.pop())
    return forms, strengths, calendar


def _page(divisions, order):
    cards = []
    for i in order:
        forms, _, calendar = divisions[i]
        for fixtures in calendar[:2]:
            cards.extend((forms[home] << 8) | forms[away] for home, away in fixtures)
    return (), tuple(cards)


def cases(seed):
    draw = Random(seed).random
    divisions = [_division(draw) for _ in range(12)]
    order = list(range(len(divisions)))
    live = [_page(divisions, order)]
    # Early and late kickoffs. Each feed delivers four results at once.
    for _ in range(2):
        pending = list(range(len(divisions)))
        while pending:
            i = pending.pop(int(draw() * len(pending)))
            forms, strengths, calendar = divisions[i]
            current = calendar[0]
            _play(draw, forms, strengths, current[:4])
            del current[:4]
            if not current:
                del calendar[0]
            if draw() < 0.20:
                order.remove(i)
                order.insert(0, i)
            live.append(_page(divisions, order))

    # A browsing session across independent historical competition groups.
    archive = []
    for _ in range(25):
        group = [_division(draw) for _ in range(12)]
        archive.append(_page(group, range(len(group))))
    return {"ordinary": ((), tuple(live)), "adverse": ((), tuple(archive))}
