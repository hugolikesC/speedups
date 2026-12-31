"""Monthly ticket contribution after venue, booking and entry charges."""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    opening, growth = rng.randint(80, 180), rng.randint(6, 24)
    price, rise = rng.randint(120, 230), rng.randint(1, 4)
    minimum = opening * price + rng.randint(5000, 35000)
    threshold = rng.randint(240, 500)
    staffing = rng.randint(8000, 25000)
    introductory = rng.randint(20, 45)
    regular = introductory + rng.randint(10, 30)
    change = (n * rng.randint(20, 40) + 99) // 100

    tickets = ("+", opening, ("*", growth, "x"))
    dimes = ("+", price, ("*", rise, "x"))
    # At ten percent of gross sales, one dime of price means one cent of rent.
    rent = (
        "if", ">=", growth * rise, opening * rise + growth * price,
        opening * price - minimum, ("*", tickets, dimes), minimum,
    )
    fee = ("if", "<", 0, 1, -change, introductory, regular)
    proceeds = ("*", tickets, ("-", ("*", 10, dimes), fee))
    extra_desk = ("if", ">", 0, growth, opening - threshold, -staffing, 0)
    return n, ("+", ("-", proceeds, rent), extra_desk)


def direct(n, expr):
    _, (_, proceeds, rent), desk = expr
    _, tickets, (_, (_, scale, dimes), fee) = proceeds
    _, opening, (_, growth, _) = tickets
    _, price, (_, rise, _) = dimes
    minimum = rent[6]
    change, introductory, regular = -fee[4], fee[5], fee[6]
    threshold, extra = opening - desk[4], desk[5]
    total = 0
    for x in range(n):
        sold = opening + x * growth
        share = sold * (price + x * rise)
        booking = introductory if x < change else regular
        total += scale * share - sold * booking
        total -= share if share >= minimum else minimum
        if sold > threshold:
            total += extra
    return total
