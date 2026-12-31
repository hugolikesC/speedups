"""Contribution margins for screen-printed tea towel orders."""

from random import Random


def _order(rng):
    # Finished towels, extra proof copies, colours, selling price in cents.
    units = 12 * rng.randint(2, 40)
    colours = rng.choice((1, 1, 2, 2, 2, 3, 4))
    proofs = colours + rng.randint(1, 3)
    price = 990 + 180 * colours - 70 * (units // 96) + rng.randrange(-90, 91, 10)
    return units, proofs, colours, price


def _blanks(rng):
    # List price per blank, contract rebate per blank, paper band, delivery.
    price = rng.randint(260, 520)
    rebate = price * rng.choice((0, 3, 5, 8)) // 100
    return price, rebate, rng.randint(12, 38), 100 * rng.randint(6, 22)


def _ink(rng):
    # More concentrated stock costs more per kilogram and uses fewer grams.
    grade = rng.randint(1, 5)
    per_kg = 1200 + 350 * grade + rng.randint(0, 250)
    per_pass = 9 - grade
    residue = rng.randint(15, 30) + per_pass
    mixing_fee = 100 * rng.randint(2, 7)
    return per_kg, per_pass, residue, mixing_fee


def _labour(rng):
    # Setup and wash minutes per screen, minutes per pass, cents per minute.
    skill = rng.randrange(3)
    setup = rng.randint(18, 26) - 3 * skill
    wash = rng.randint(7, 12) - skill
    return setup, wash, 3 - skill, 30 + 6 * skill + rng.randrange(5)


def _margin():
    units, proofs, colours, price = (("col", 0, k) for k in range(4))
    blank, rebate, band, freight = (("col", 1, k) for k in range(4))
    per_kg, grams, residue, mixing = (("col", 2, k) for k in range(4))
    setup, wash, per_pass, rate = (("col", 3, k) for k in range(4))

    printed = ("+", units, proofs)
    sales_after_bands = ("*", units, ("-", price, band))
    materials = ("+", freight, ("*", printed, ("-", blank, rebate)))
    screen_minutes = ("+", ("+", setup, wash), ("*", printed, per_pass))
    screen_cents = ("+", mixing, ("*", rate, screen_minutes))
    margin_cents = ("-", ("-", sales_after_bands, materials), ("*", colours, screen_cents))

    # Grams times cents per kilogram gives thousandths of a cent directly.
    screen_grams = ("+", residue, ("*", printed, grams))
    ink_cost = ("*", per_kg, ("*", colours, screen_grams))
    return ("-", ("*", 1000, margin_cents), ink_cost)


def generate(seed, n):
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("Expected 1 to 8192 orders")
    rng = Random(seed)
    orders = tuple(_order(rng) for _ in range(n))
    suppliers = tuple(_blanks(rng) for _ in range((n + 1) // 2))
    inks = tuple(_ink(rng) for _ in range((n + 2) // 3))
    crews = tuple(_labour(rng) for _ in range((n + 3) // 4))
    return (orders, suppliers, inks, crews), _margin()
