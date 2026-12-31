"""One-pass moments for the fixed BT grain harvest expression."""


def solve(tables, expr):
    """Sum the BT formula specified in README.md over all three tables."""
    plots, plans, seasons = tables
    if not plots or not plans or not seasons:
        return 0

    area = stored = stored2 = base = heat = 0
    for a, s, baseline, cost in plots:
        area += a
        water = a * s
        stored += water
        stored2 += water * s
        base += a * baseline
        heat += a * cost

    retained = rain = rain2 = hot = sun = 0
    for r, days, light, loss in seasons:
        keep = 100 - loss
        retained += keep
        water = keep * r
        rain += water
        rain2 += water * r
        hot += keep * days
        sun += keep * light

    # Absorb the squared target penalty into each plan's gain.
    net_gain = extra_days = water_cost = target_cost = 0
    for target, gain, penalty, extra in plans:
        weighted = penalty * target
        net_gain += gain - weighted * target
        extra_days += extra
        water_cost += penalty
        target_cost += weighted

    # Moments of stored water plus rain, weighted by area and retention.
    first = stored * retained + area * rain
    second = stored2 * retained + 2 * stored * rain + area * rain2
    common = base * retained + area * sun - heat * hot
    return (
        len(plans) * common
        + retained * (area * net_gain - heat * extra_days)
        + 2 * target_cost * first
        - water_cost * second
    )
