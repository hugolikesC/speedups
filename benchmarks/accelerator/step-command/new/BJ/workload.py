"""Replay target-throwing heats on a two-team scoreboard."""


def _heat(red_hits, blue_hits, next_stake):
    # A heat's recorded hits determine where the current bonus goes.
    return (
        (1, 0, int(red_hits > blue_hits), red_hits),
        (0, 1, int(blue_hits > red_hits), blue_hits),
        (0, 0, int(red_hits == blue_hits), next_stake),
    )


def generate(seed, ticks):
    from random import Random

    rng = Random(seed)
    stake = 1 + rng.getrandbits(2)
    state = (10 + rng.getrandbits(6), 10 + rng.getrandbits(6), stake)
    first_winner = 1 if rng.getrandbits(1) else -1
    results = (0, first_winner, -first_winner, first_winner, 0)
    schedule = []
    for heat, winner in enumerate(results, 1):
        hits = 4 + rng.getrandbits(2)
        gap = 1 + rng.getrandbits(1)
        red = hits + (gap if winner == 1 else 0)
        blue = hits + (gap if winner == -1 else 0)
        # Heat four sets up the double stake for heat five.
        schedule.append(_heat(red, blue, 2 * stake if heat == 4 else stake))
    return state, tuple(schedule), ticks


def direct(state, schedule, ticks):
    if not ticks:
        return state
    red, blue, bonus = state
    plan = tuple((step[0][-1], step[1][-1], step[2][-1]) for step in schedule)
    rounds, tail = divmod(ticks, len(plan))
    for block in range(rounds + 1):
        for a, b, stake in (plan if block < rounds else plan[:tail]):
            red += a
            blue += b
            if a > b:
                red += bonus
                bonus = stake
            elif b > a:
                blue += bonus
                bonus = stake
            else:
                bonus += stake
    return red, blue, bonus
