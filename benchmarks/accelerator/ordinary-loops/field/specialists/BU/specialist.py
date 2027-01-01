"""Sum paint orders in repeating groups of panel sizes.

Once the tax allowance is gone, the gross price per square metre tends
to 110 times the price per mL. Bound the rounding error to find when
each colour always buys one coat or always buys two. At an exact tie
the rounding itself repeats. Across repeats the dose grows quadratically,
so only one period of panels needs to be visited after the initial run.
"""

from itertools import cycle
from math import isqrt, lcm


def total(n, first_mm, prices, allowance, budget):
    if n <= 0 or not prices:
        return 0

    colours = len(prices)
    end = first_mm + n
    direct_until = end
    spacing = 5000
    coats = []
    if n > colours and min(prices) >= 0:
        # Scale the gross quote by 1,000,000 to compare with budget * area.
        # Dose rounding adds 0..9999 square mm. Tax rounding adds between
        # -0.4 and 0.5 cents. Past the bounds below the margin dominates.
        last_area = 0
        for price in prices:
            rate = 110 * price
            if rate < budget:
                error = rate * 9999 + 500000
                last_area = max(last_area, error // (budget - rate))
                coats.append(2)
            elif rate > budget:
                last_area = max(last_area, 400000 // (rate - budget))
                coats.append(1)
            else:
                # A 50000 mm step changes the dose by a multiple of ten.
                # This preserves the tax residue as well as the dose residue.
                spacing = 50000
                coats.append(0)
        direct_until = isqrt(last_area) + 1

    side = first_mm
    volume = 0
    while side < end and (side < direct_until or allowance > 0):
        area = side * side
        dose = (area + 9999) // 10000
        cost = dose * prices[(side - first_mm) % colours]
        volume += dose
        allowance = allowance - cost if allowance > cost else 0
        cap = budget * area // 1000000
        # A rounded tax of at most t cents allows up to 10*t + 4 taxable cents.
        if cost <= cap and cost - allowance <= 10 * (cap - cost) + 4:
            volume += dose
            allowance = allowance - cost if allowance > cost else 0
        side += 1
    if side == end:
        return volume

    phase = (side - first_mm) % colours
    counts = cycle(coats[phase:] + coats[:phase] if phase else coats)
    period = lcm(spacing, colours)
    laps, tail = divmod(end - side, period)
    # The first tail positions appear one extra time. A shift by k periods
    # adds (2*s*k*period + k*k*period*period) / 10000 whole mL per coat.
    for copies, width in ((laps + 1, tail), (laps, period - tail)):
        if not copies or not width:
            continue
        sides = range(side, side + width)
        if copies == 1 and spacing == 5000:
            for s, count in zip(sides, counts):
                volume += count * ((s * s + 9999) // 10000)
        else:
            linear = (period // 5000) * (copies * (copies - 1) // 2)
            squares = copies * (copies - 1) * (2 * copies - 1) // 6
            constant = (period * period // 10000) * squares
            for s, count in zip(sides, counts):
                area = s * s
                dose = (area + 9999) // 10000
                if count == 0:
                    cost = dose * (budget // 110)
                    gross = cost + (cost + 5) // 10
                    count = 1 + (gross <= budget * area // 1000000)
                volume += count * (copies * dose + linear * s + constant)
        side += width
    return volume
