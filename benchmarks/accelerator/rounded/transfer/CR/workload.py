"""Advance group passes for an exhibition's evening light show.

The organizer makes one prepaid order at a proposed booking minute. Each
pass covers a whole group, so even one extra visitor requires another pass.
Sum the quotes over equally likely booking minutes before averaging them.
All amounts are in hundredths of a cent to retain the small price increases.
"""

from random import Random


def generate(seed, n):
    draw = Random(seed).randint
    confirmed = draw(25, 180)
    daily = draw(35, 420)
    capacity = draw(6, 16)
    # Forecast confirmed + daily*x/1440 visitors. Adding d-1 before
    # floor division charges for any partly filled group up front.
    d = 1440 * capacity
    b = 1440 * confirmed + d - 1

    # One booking fee per order. Every pass gets the price at purchase.
    fee = 100 * draw(150, 450)
    opening = 10000 * draw(24, 60)
    rise = draw(1, 3)
    c = (fee, 0, opening, 0, rise, 0, 0, 0, 0, 0)
    return n, daily, b, d, c


def direct(n, a, b, d, c):
    capacity = d // 1440
    confirmed = (b - d + 1) // 1440
    fee, opening, rise = c[0], c[2], c[4]
    total = 0
    for minute in range(n):
        visitors = confirmed + (minute * a + 1439) // 1440
        passes = (visitors + capacity - 1) // capacity
        price = opening + minute * rise
        total += fee + passes * price
    return total
