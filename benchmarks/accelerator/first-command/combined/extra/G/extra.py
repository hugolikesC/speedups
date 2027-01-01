"""Print and mailing budgets for a small publisher, in cents."""

import random as _random


def _printing(seed):
    rng = _random.Random(2 * seed)
    copies = rng.randint(80, 150)
    growth = rng.randint(31, 57)
    sections = rng.randint(6, 11)
    offset = rng.randint(7, 16)
    digital = offset + rng.randint(14, 21)
    plate = rng.randint(3300, 6000)
    setup = rng.randint(12000, 22500)
    return copies, growth, sections, digital, offset, plate, setup


def curve(seed, n):
    """Budget the cheaper press per anthology volume as circulation grows.

    Each volume adds one 16-page section. Offset printing needs a press
    setup per volume and plates per section. Both presses charge per
    printed section per copy.
    """
    copies, growth, sections, digital, offset, plate, setup = _printing(seed)
    run = ("+", copies, ("*", growth, "x"))
    size = ("+", sections, "x")
    digital_bill = ("*", digital, ("*", run, size))
    offset_bill = ("+", setup, ("*", size, ("+", plate, ("*", offset, run))))
    # Digital minus offset is (gap * run - plate) * size - setup.
    gap = digital - offset
    a = gap * growth
    b = gap * (copies + growth * sections) - plate
    c = (gap * copies - plate) * sections - setup
    return n, ("if", "<=", a, b, c, digital_bill, offset_bill)


def curve_direct(seed, n):
    """Compare both quotes for each volume and add the winning prices."""
    copies, growth, sections, digital, offset, plate, setup = _printing(seed)
    total = 0
    for _ in range(n):
        printed = copies * sections
        first = digital * printed
        second = setup + plate * sections + offset * printed
        total += first if first <= second else second
        copies += growth
        sections += 1
    return total


def _mailing(seed):
    rng = _random.Random(2 * seed + 1)
    grams = rng.randint(45, 130)
    insert = rng.randint(6, 18)
    band = rng.choice((25, 50, 100))
    readers = rng.randint(90, 550)
    new = rng.randint(2, 17)
    base = rng.randint(55, 115)
    fee = rng.randint(25, 65)
    return grams, insert, band, readers, new, base, fee


def rounded(seed, n):
    """Sum bulletin postage as each issue gains an insert and subscribers.

    Each envelope costs a base rate plus a fee per started weight band.
    The initial mass includes the envelope.
    """
    grams, insert, band, readers, new, base, fee = _mailing(seed)
    # Multiply the per-envelope price base + fee*y by readers + new*x.
    c = (base * readers, base * new, fee * readers, 0, fee * new, 0, 0, 0, 0, 0)
    return n, insert, grams + band - 1, band, c


def rounded_direct(seed, n):
    """Price each mailing separately, counting a partial band in full."""
    grams, insert, band, readers, new, base, fee = _mailing(seed)
    total = 0
    for _ in range(n):
        bands = 1 + (grams - 1) // band
        total += readers * (base + bands * fee)
        grams += insert
        readers += new
    return total
