"""Daily milk forecast errors for a café selling two latte sizes."""

from random import Random


def _shift(rng, low, high, mix):
    # Forecast total demand and the percentage ordering small cups.
    expected = rng.randint(low, high)
    percent = rng.randint(mix - 10, mix + 10)
    small = (expected * percent + 50) // 100

    # Traffic varies for both sizes together. Customers may also switch sizes.
    sold = (expected * rng.randint(82, 118) + 50) // 100
    actual_mix = percent + rng.randint(-6, 6)
    actual_small = (sold * actual_mix + 50) // 100
    return small, expected - small, actual_small, sold - actual_small


def _pour_test(rng):
    small = rng.randint(130, 160)
    large = small + rng.choice((65, 70, 75, 80))
    # A shared fill bias affects both readings from one calibration.
    bias = rng.randint(-6, 8)
    return (small, large, small + bias + rng.randint(-3, 3),
            large + bias + rng.randint(-4, 4))


def _daily_draw(offset):
    # The first two fields describe the plan and the last two the observation.
    small = ("+", ("col", 0, offset), ("col", 1, offset))
    large = ("+", ("col", 0, offset + 1), ("col", 1, offset + 1))
    return ("+", ("*", small, ("col", 2, offset)),
            ("*", large, ("col", 2, offset + 1)))


def generate(seed, n):
    """Pair morning and afternoon sales with one shared daily pour test."""
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("n must be an integer from 1 to 8192")
    rng = Random(seed)
    mornings = tuple(_shift(rng, 75, 190, 48) for _ in range(n))
    afternoons = tuple(_shift(rng, 30, 115, 61) for _ in range(n))
    pours = tuple(_pour_test(rng) for _ in range(max(1, n // 4)))
    error = ("-", _daily_draw(2), _daily_draw(0))
    return (mornings, afternoons, pours), ("*", error, error)
