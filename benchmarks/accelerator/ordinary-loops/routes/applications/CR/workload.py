"""How much will an orchard earn from lots of increasing apple yield?

Each harvest period delivers the same number of apples. Lot mass rises
by a fixed number of grams per period. A buyer pays the fresh fruit rate
when the average apple meets a minimum weight and the juice rate otherwise.
Rates are microdollars per gram, so the result is in microdollars.

The fixtures vary lot size, grade cutoff, growth and both prices. They
start near the grade boundary to exercise short runs. Very long runs
extend the linear trend solely to test arithmetic.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    apples = 1000 * rng.randint(15, 30)
    minimum_grams = rng.randint(130, 165)
    gain = rng.randint(1, 3)
    deficit = rng.randint(-gain, min((n + 1) * gain, 35 * apples))
    first_grams = apples * minimum_grams - deficit
    fresh_rate = 25 * rng.randint(52, 96)
    juice_rate = 25 * rng.randint(10, 28)
    return n, apples, minimum_grams, first_grams, gain, fresh_rate, juice_rate


def total(n, apples, minimum_grams, first_grams, gain, fresh_rate, juice_rate):
    revenue = 0
    for i in range(n):
        grams = first_grams + i * gain
        rate = fresh_rate if grams >= apples * minimum_grams else juice_rate
        revenue += grams * rate
    return revenue


def check(n, apples, minimum_grams, first_grams, gain, fresh_rate, juice_rate):
    # Price the whole crop as fresh, then discount the initial low-grade lots.
    deficit = apples * minimum_grams - first_grams
    low = min(n, max(0, (deficit + gain - 1) // gain))
    crop = n * (2 * first_grams + (n - 1) * gain) // 2
    pressed = low * (2 * first_grams + (low - 1) * gain) // 2
    return crop * fresh_rate - pressed * (fresh_rate - juice_rate)
