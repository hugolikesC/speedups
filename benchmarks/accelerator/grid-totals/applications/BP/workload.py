"""Total replay time for paired drills in a toy game's score simulator.

A training preset uses the first x+1 dash routes and the first y+1 pass
targets in two ordered lists. To check solo scoring the simulator plays
each route and target once. To check combo scoring it then plays every
possible dash and pass pair once, resetting after each pair.

A preset needs enough solo attempts for a warm-up and must fit the solo
time budget. Limits on the ratio of list sizes balance drill coverage.
Sum the simulated seconds across all permissible presets, including the
combo tests. Only the solo phase counts toward the time budget.
"""

from random import Random


def generate(seed, width, height):
    rng = Random(seed)
    dash = rng.randint(3, 5)
    throw = rng.randint(6, 9)
    reset = rng.randint(1, 4)
    combo = dash + throw + reset
    routes_per_target = rng.randint(2, 4)
    targets_per_route = rng.randint(2, 4)

    # Scale to the largest balanced selection, including for unequal lists.
    routes = min(width, routes_per_target * height)
    targets = min(height, targets_per_route * width)
    warmup = (rng.randint(2, 4) * (routes + targets) + 9) // 10
    share = rng.randint(6, 8)
    # Rounding both counts up preserves the integer ratio limits. With
    # nonempty lists this selection meets the minimum as well as the cap.
    budget = (dash * ((share * routes + 9) // 10)
              + throw * ((share * targets + 9) // 10))

    # Move the constant parts of the one-based counts to the right.
    rules = ((-1, -1, 2 - warmup),
             (dash, throw, budget - dash - throw),
             (1, -routes_per_target, routes_per_target - 1),
             (-targets_per_route, 1, targets_per_route - 1))
    # Solo seconds plus combo seconds times (x+1)*(y+1).
    c = (dash + throw + combo, dash + combo, throw + combo, 0, combo,
         0, 0, 0, 0, 0)
    return width, height, rules, c


def direct(width, height, rules, c):
    """Play each allowed preset, hoisting the four bounds per route count."""
    if not width or not height:
        return 0
    minimum, timed, route_limit, target_limit = rules
    warmup = 2 - minimum[2]
    dash, throw, spare = timed
    budget = spare + dash + throw
    routes_per_target = -route_limit[1]
    targets_per_route = -target_limit[0]
    combo = c[4]

    seconds = 0
    for x in range(width):
        routes = x + 1
        solo_dash = dash * routes
        if solo_dash + throw > budget:
            break
        least = max(warmup - routes,
                    (routes + routes_per_target - 1) // routes_per_target)
        most = min(targets_per_route * routes, (budget - solo_dash) // throw)
        if least > most or least > height:
            continue
        per_target = throw + combo * routes
        for y in range(height):
            targets = y + 1
            if targets > most:
                break
            if targets >= least:
                seconds += solo_dash + per_target * targets
    return seconds
