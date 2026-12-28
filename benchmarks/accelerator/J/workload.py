"""Estimate sheet withdrawals for batches of adhesive package labels."""

from functools import cache
from math import gcd
from random import Random


# Tenths of a millimetre. One gap is added back at the far edge of each axis.
_GAP = 20
_ACROSS = 1980 + _GAP
_DOWN = 2780 + _GAP
_RUN = 500
_SETUP = 2
_PACK = 5


def label():
    return "Package label layouts and sheet withdrawals"


def cases(seed):
    draw = Random(seed).random
    stock = ((400, 200), (500, 250), (500, 300), (600, 400),
             (700, 500), (800, 500), (1000, 500), (1020, 1520))

    def pick(n):
        return int(draw() * n)

    def stream(bespoke):
        frames = []
        for _ in range(24):
            items = []
            for _ in range(180 + pick(81)):
                if bespoke:
                    w, h = 350 + pick(550), 600 + pick(700)
                elif pick(10) < 7:
                    w, h = stock[pick(len(stock))]
                else:
                    w, h = 250 + pick(1901), 200 + pick(2101)
                if pick(4) == 0:
                    w, h = h, w
                items.append((w << 16) | h)
            frames.append(((), tuple(items)))
        return (), tuple(frames)

    return {"ordinary": stream(False), "adverse": stream(True)}


def _geometry(item):
    w, h = item >> 16, item & 65535
    if w <= 0 or h == 0:
        return None
    if w > h:
        w, h = h, w
    x, y = w + _GAP, h + _GAP
    if x > _ACROSS or y > _DOWN:
        return None
    return x, y, _ACROSS // x, _ACROSS // y


def score(item):
    """Greatest yield using full horizontal rows, with rotation per row."""
    geometry = _geometry(item)
    if geometry is None:
        return 0
    x, y, a, b = geometry
    if a == b:
        return b * (_DOWN // x)
    if not b:
        return a * (_DOWN // y)
    best = 0
    for tall in range(_DOWN // y + 1):
        short = (_DOWN - tall * y) // x
        count = tall * a + short * b
        if count > best:
            best = count
    return best


def post(value):
    """Sheets to withdraw in whole packs, or -1 for an impossible layout."""
    if not value:
        return -1
    sheets = (_RUN + value - 1) // value + _SETUP
    return _PACK * ((sheets + _PACK - 1) // _PACK)


def _withdraw(item):
    geometry = _geometry(item)
    if geometry is None:
        return -1
    x, y, a, b = geometry
    if a == b:
        return post(b * (_DOWN // x))
    if not b:
        return post((_DOWN // y) * a)

    # Within each residue class modulo b/gcd(a,b), yield is monotone.
    # Start at the denser end and take one representative of each class.
    slope = a * x - b * y
    if slope > 0:
        tall, step = _DOWN // y, -1
        best = tall * a + ((_DOWN - tall * y) // x) * b
    else:
        tall, step = 0, 1
        best = (_DOWN // x) * b
    if a % b == 0:
        return post(best)
    period = b // gcd(a, b)
    if period == 2:
        tall += step
        other = tall * a + ((_DOWN - tall * y) // x) * b
        return post(max(best, other))

    # The fractional relaxation bounds all remaining layouts. Stop when
    # even its integer part cannot save one pack of sheets.
    sheets = post(best)
    budget = sheets - _PACK - _SETUP
    for _ in range(1, period):
        tall += step
        upper = (_DOWN * b + slope * tall) // x
        if upper * budget < _RUN:
            break
        capacity = tall * a + ((_DOWN - tall * y) // x) * b
        if capacity * budget >= _RUN:
            sheets = post(capacity)
            budget = sheets - _PACK - _SETUP
    return sheets


def special(payload):
    """Share complete estimates only within this job."""
    _, frames = payload
    quote = cache(_withdraw)
    return tuple(tuple(map(quote, items)) for _, items in frames)
