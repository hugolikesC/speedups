"""Settle an event catering invoice for a sold-out fan-shaped venue.

Rows widen toward the back. The quote deducts a uniform advance per row.
Positive cents are due to the caterer and negative cents are a refund.
Large row counts extrapolate the seating plan for arithmetic tests.
"""

from random import Random


def generate(seed, n):
    draw = Random(seed).randint
    first = draw(n // 6, n // 3)
    last = draw(n // 2, 3 * n // 4)
    seats = ("+", draw(12, 24), ("*", draw(1, 2), "x"))

    # Front rows get tray service. The per-seat fee rises with the
    # distance walked from the serving counter at row zero.
    tray_fee = ("+", draw(450, 700), ("*", draw(3, 8), "x"))
    front = ("*", seats, tray_fee)
    # Middle rows get a drink per seat. Rear rows share one urn per row.
    drinks = ("*", seats, draw(75, 145))
    urn = draw(650, 1100)
    advance = draw(1200, 1650)

    # (x-first)*(x-last) <= 0 includes both ends of the drinks section.
    ends = ("if", "<", 0, 1, -first, front, urn)
    service = ("if", "<=", 1, -first-last, first*last, drinks, ends)
    return n, ("-", service, advance)


def direct(n, expr):
    _, service, advance = expr
    drinks, ends = service[5], service[6]
    first = -ends[4]
    last = -service[3] - first
    _, seats, per_drink = drinks
    front_size, increase = seats[1], seats[2][1]
    tray_fee, urn = ends[5][2], ends[6]
    base, per_row = tray_fee[1], tray_fee[2][1]

    balance = 0
    for row in range(n):
        guests = front_size + row * increase
        if row < first:
            charge = guests * (base + row * per_row)
        elif row <= last:
            charge = guests * per_drink
        else:
            charge = urn
        balance += charge - advance
    return balance
