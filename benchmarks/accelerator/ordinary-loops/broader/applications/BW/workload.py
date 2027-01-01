"""Find the best one-unit resale profit from daily wholesale prices.

Each quote is in cents. A purchase must precede the sale by at least one
day. The result is the greatest profit in cents before fees, or zero if
skipping the trade is at least as good.
"""

from itertools import combinations
from random import Random


def generate(seed, n):
    rng = Random(seed)
    usual_price = rng.randint(1800, 6200)
    price = usual_price
    prices = []
    for _ in range(n):
        # Some quotes hold steady. New quotes drift back toward the usual price.
        if rng.randrange(5):
            price += (usual_price - price) // 16 + rng.randint(-40, 40)
        prices.append(price)
    return (prices,)


def total(prices):
    if len(prices) < 2:
        return 0
    quotes = iter(prices)
    cheapest = next(quotes)
    best = 0
    for price in quotes:
        # Only earlier days are eligible purchase dates for today's sale.
        profit = price - cheapest
        if profit > best:
            best = profit
        if price < cheapest:
            cheapest = price
    return best


def check(prices):
    best = 0
    for purchase, sale in combinations(prices, 2):
        best = max(best, sale - purchase)
    return best
