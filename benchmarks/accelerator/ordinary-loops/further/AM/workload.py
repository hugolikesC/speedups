"""Sum storage quotes in cents for orders of takeaway cups and lids.

Each order includes at least one case of each product. Sealed cases in the
receiving bay use one extra litre each for packaging. The stockroom bills
by the unpacked litre. Only orders that fit in both places get a quote.
"""

from random import Random


def generate(seed, n, h):
    rng = Random(seed)
    cup_litres = rng.randint(22, 28)
    lid_litres = rng.randint(8, 10)
    cents_per_litre = rng.randint(2, 9)

    # Size both spaces to just accommodate the same midrange order.
    cup_cases = max(1, (n + 1) // 2)
    lid_cases = max(1, (h + 1) // 2)
    stockroom = cup_cases * cup_litres + lid_cases * lid_litres
    bay = stockroom + cup_cases + lid_cases
    return n + 1, h + 1, cup_litres, lid_litres, stockroom, bay, cents_per_litre


def total(cup_stop, lid_stop, cup_litres, lid_litres, stockroom, bay, cents_per_litre):
    quotes = 0
    for cups in range(1, cup_stop):
        for lids in range(1, lid_stop):
            if (
                cups * cup_litres + lids * lid_litres <= stockroom
                and cups * (cup_litres + 1) + lids * (lid_litres + 1) <= bay
            ):
                quotes += (cups * cup_litres + lids * lid_litres) * cents_per_litre
    return quotes


def check(cup_stop, lid_stop, cup_litres, lid_litres, stockroom, bay, cents_per_litre):
    # Group orders by case count. Replacing a lid case with a cup case
    # adds a fixed volume while leaving the packaging allowance unchanged.
    extra = cup_litres - lid_litres
    litres = 0
    for cases in range(2, cup_stop + lid_stop - 1):
        base = cases * lid_litres
        space = min(stockroom, bay - cases)
        first = max(1, cases - (lid_stop - 1))
        last = min(cup_stop - 1, cases - 1, (space - base) // extra)
        if first <= last:
            options = last - first + 1
            litres += options * base + extra * (first + last) * options // 2
    return litres * cents_per_litre
