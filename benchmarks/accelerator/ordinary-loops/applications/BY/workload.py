"""Score ticket mixes for a theater's subsidized matinee.

The grant sets a minimum audience and a ceiling on ticket receipts in
whole dollars. Each adult seat earns one point and each youth seat earns
extra points. The theater sums these scores across eligible mixes, counting
each pair of ticket counts once.
"""

from random import Random


def generate(seed, n, h):
    rng = Random(seed)
    adult_price = rng.randint(18, 28)
    youth_price = rng.randint(5, 12)
    youth_points = rng.randint(2, 4)

    # Each category includes the option of selling zero tickets.
    adult_quota = max(0, n - 1)
    youth_quota = max(0, h - 1)
    capacity = adult_quota + youth_quota
    sellout = adult_quota * adult_price + youth_quota * youth_price
    minimum = (capacity * rng.randint(30, 40) + 99) // 100
    ceiling = min(10**15, sellout * rng.randint(54, 67) // 100)
    return n, h, minimum, ceiling, adult_price, youth_price, youth_points


def total(adult_counts, youth_counts, minimum, ceiling, adult_price, youth_price, youth_points):
    points = 0
    for adults in range(adult_counts):
        for youths in range(youth_counts):
            if (adults + youths >= minimum
                    and adult_price * adults + youth_price * youths <= ceiling):
                points += adults + youth_points * youths
    return points


def check(adult_counts, youth_counts, minimum, ceiling, adult_price, youth_price, youth_points):
    # For a fixed audience, start at the youth price for every seat.
    # Each adult substitution consumes the same amount of the budget.
    premium = adult_price - youth_price
    points = 0
    for audience in range(minimum, adult_counts + youth_counts - 1):
        first = max(0, audience - (youth_counts - 1))
        affordable = (ceiling - audience * youth_price) // premium
        last = min(audience, adult_counts - 1, affordable)
        if first <= last:
            mixes = last - first + 1
            adult_seats = (first + last) * mixes // 2
            youth_seats = audience * mixes - adult_seats
            points += adult_seats + youth_points * youth_seats
    return points
