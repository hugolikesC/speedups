"""Sum a stationery shop's daily picking fees and surcharges in cents.

Pair the first and last pack counts to sum the arithmetic progression.
Read the merchandise subtotals from cheapest to dearest, reversing the
days if necessary. Only a prefix pays the surcharge. The endpoints settle
constant subtotals and all-or-none cases before any division by the step.
"""


def total(days, first_packs, daily_growth, pack_price, pick_fee, threshold, surcharge):
    if days <= 0:
        return 0
    last_packs = first_packs + (days - 1) * daily_growth
    packs = days * (first_packs + last_packs) // 2
    picking = packs * pick_fee

    low = first_packs * pack_price
    high = last_packs * pack_price
    if low > high:
        low, high = high, low
    if threshold <= low:
        return picking
    if threshold > high:
        return picking + days * surcharge

    # The last qualifying subtotal is at most threshold - 1 cents.
    step = abs(daily_growth * pack_price)
    charged_days = (threshold - 1 - low) // step + 1
    return picking + charged_days * surcharge
