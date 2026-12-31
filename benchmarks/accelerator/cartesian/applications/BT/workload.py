"""Synthetic grain harvest scenarios for plots, planting plans and seasons."""

from random import Random


def _plot(rng):
    area_m2 = 1000 * rng.randrange(20, 601)
    stored_cm = rng.randrange(4, 13)
    baseline = 5100 + 160 * stored_cm + rng.randrange(401)
    heat_cost = 56 - 2 * stored_cm + rng.randrange(-4, 5)
    return area_m2, stored_cm, baseline, heat_cost


def _plan(rng):
    maturity = rng.randrange(-3, 4)
    sowing_week = rng.randrange(-2, 3)
    target_cm = 45 + 2 * maturity + rng.randrange(-1, 2)
    gain = 120 * maturity - 30 * sowing_week**2 + rng.randrange(-100, 101)
    water_cost = rng.choice((1, 2, 2, 3))
    extra_hot_days = maturity + sowing_week
    return target_cm, gain, water_cost, extra_hot_days


def _season(rng):
    rain_cm = rng.randrange(25, 56)
    hot_days = 6 + (55 - rain_cm) // 3 + rng.randrange(7)
    sunlight_adjustment = 12 * (40 - rain_cm) + rng.randrange(-90, 91)
    loss_percent = 1 + rng.randrange(3) + max(0, rain_cm - 42) // 3
    return rain_cm, hot_days, sunlight_adjustment, loss_percent


def _harvest():
    area, stored, baseline, heat_cost = (("col", 0, i) for i in range(4))
    target, gain, water_cost, extra_days = (("col", 1, i) for i in range(4))
    rain, hot_days, sunlight, loss = (("col", 2, i) for i in range(4))

    gap = ("-", ("+", stored, rain), target)
    water_penalty = ("*", water_cost, ("*", gap, gap))
    heat_penalty = ("*", heat_cost, ("+", hot_days, extra_days))
    potential = ("+", ("+", baseline, gain), sunlight)
    kg_per_ha = ("-", potential, ("+", water_penalty, heat_penalty))
    # Square metres and percentage points together cancel the kg to mg scale.
    return ("*", ("*", area, kg_per_ha), ("-", 100, loss))


def generate(seed, n):
    """Return every source row and the expression for one combination."""
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("Expected between 1 and 8192 plots")
    rng = Random(seed)
    plots = tuple(_plot(rng) for _ in range(n))
    plans = tuple(_plan(rng) for _ in range((n + 15) // 16))
    seasons = tuple(_season(rng) for _ in range(n))
    return (plots, plans, seasons), _harvest()
