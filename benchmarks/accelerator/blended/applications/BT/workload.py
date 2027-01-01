"""Quote one of each size in an exhibition stand order, in cents.

Each successive stand adds one back wall panel. The deck spans the wall
and two end margins, rounded up to whole square floor sections. It is one
section deeper than it is wide to include a front apron. A quantity tier
sets the rate for all panels on that stand. The venue charges handling on
sections above the standard delivery allowance for each stand.

Lengths are in centimetres. Large orders extrapolate this size progression.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    first = rng.randint(2, 3)
    width = rng.choice((75, 90, 105))
    margin = rng.choice((5, 10, 15, 20))
    pitch = rng.choice((60, 80, 100))
    # Bias the opening span so a floor division counts a partly used section.
    offset = first * width + 2 * margin + pitch - 1

    tier = rng.randint(6, 11)
    standard = 100 * rng.randint(35, 65)
    trade = standard - 50 * rng.randint(3, 7)
    rate = trade
    if rng.randrange(2):
        bulk = tier + rng.randint(5, 10)
        lower = trade - 50 * rng.randint(2, 5)
        rate = ("if", "x", "<", 0, 1, first - bulk, trade, lower)
    schedule = ("if", "x", "<", 0, 1, first - tier, standard, rate)
    wall = ("*", ("+", first, "x"), schedule)

    section_rate = 25 * rng.randint(22, 64)
    allowance = rng.choice((42, 56, 64, 72, 80, 90, 110, 120))
    handling = 5 * rng.randint(8, 35)
    sections = ("*", "y", ("+", "y", 1))
    excess = ("if", "y", ">", 1, 1, -allowance,
              ("*", handling, ("-", sections, allowance)), 0)
    deck = ("+", ("*", section_rate, sections), excess)
    return n, width, offset, pitch, ("+", wall, deck)


def direct(n, a, b, d, expr):
    _, wall, deck = expr
    first = wall[1][1]
    schedule = wall[2]
    tier = first - schedule[5]
    standard, trade = schedule[6:]
    if type(trade) is tuple:
        bulk = first - trade[5]
        trade, lower = trade[6:]
    else:
        bulk, lower = first + n, trade

    section_rate = deck[1][1]
    allowance = -deck[2][5]
    handling = deck[2][6][1]
    span = b - d + 1
    total = 0
    for x in range(n):
        panels = first + x
        if panels < tier:
            price = standard
        elif panels < bulk:
            price = trade
        else:
            price = lower
        across, leftover = divmod(span, d)
        if leftover:
            across += 1
        pieces = across * (across + 1)
        total += panels * price + pieces * section_rate
        if pieces > allowance:
            total += (pieces - allowance) * handling
        span += a
    return total
