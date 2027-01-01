"""Find the best one-unit resale profit, in cents, with the purchase first.

Keep the sale price that would tie the best profit at the cheapest quote
so far. Quotes between those two prices need only comparisons. Recompute
the profit on a better sale and move the threshold on a cheaper purchase.
Both decisions use the prices from earlier days.
"""


def total(prices):
    if len(prices) < 2:
        return 0

    days = iter(prices)
    cheapest = threshold = next(days)
    best = 0
    for price in days:
        # The threshold is always cheapest + best, even after a price drop.
        if price > threshold:
            best = price - cheapest
            threshold = price
        elif price < cheapest:
            cheapest = price
            threshold = price + best
    return best
