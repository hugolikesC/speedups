"""Net booth rent in cents for a makers' festival, starting on day zero."""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    # Residents open the festival. One visiting row joins each morning
    # after opening day until the guest space is full.
    residents = rng.randint(12, 36)
    row = rng.randint(3, 8)
    rows = rng.randint(2, 5)
    guests = ("if", "<", 0, 1, -rows, ("*", row, "x"), row * rows)

    # Evening trading starts on the same day as a temporary sponsorship.
    # Lighting applies to every occupied booth for all remaining days.
    first = rng.randint(1, n // 2)
    last = first + rng.randint(0, n // 3 - 1)
    rent = 100 * rng.randint(24, 52)
    lighting = ("if", ">=", 0, 1, -first, 50 * rng.randint(10, 18), 0)
    bill = ("*", ("+", residents, guests), ("+", rent, lighting))

    # Only resident makers get the credit, including both boundary days.
    credit = ("if", "<=", 1, -first - last, first * last, -50 * rng.randint(4, 9), 0)
    return n, ("+", bill, ("*", residents, credit))


def direct(n, expr):
    _, bill, sponsorship = expr
    _, (_, residents, guests), (_, rent, lighting) = bill
    _, sponsored, credit = sponsorship
    row, capacity = guests[5][1], guests[6]
    first = -lighting[4]
    # The middle coefficient is the negative sum of the two dates.
    last = -credit[3] - first
    cents = 0
    for day in range(n):
        booths = residents + min(day * row, capacity)
        cents += booths * rent
        if day >= first:
            cents += booths * lighting[5]
            if day <= last:
                cents += sponsored * credit[5]
    return cents
