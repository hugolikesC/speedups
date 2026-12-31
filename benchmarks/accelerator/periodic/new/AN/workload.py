"""Forecast light rail odometers through a repeating weekly duty roster."""

from itertools import cycle


def generate(seed, ticks):
    stream = seed & 0xFFFFFFFFFFFFFFFF

    def draw(limit):
        nonlocal stream
        stream = (6364136223846793005 * stream + 1442695040888963407) & 0xFFFFFFFFFFFFFFFF
        return (stream * limit) >> 64

    # All distances are in units of 100 metres.
    trunk_lap = 185 + draw(81)
    branch_lap = 110 + draw(61)
    trunk_yard = 12 + draw(25)
    branch_yard = 8 + draw(21)
    prior_trunk = trunk_lap * (20 + draw(400))
    prior_branch = branch_lap * (20 + draw(400))
    state = (
        350000 + draw(500001), 350000 + draw(500001), 350000 + draw(500001),
        prior_trunk + prior_branch, 2 * prior_trunk + prior_branch,
    )

    # Trunk and branch round trips, then the trunk position exchanged
    # with the branch car after service. Position zero means no exchange.
    week = ((10, 11, 0), (11, 10, 1), (10, 10, 0), (11, 10, 0),
            (12, 12, 0), (8, 8, 2), (6, 7, 0))
    schedule = []
    for main_runs, local_runs, exchange in week:
        main = main_runs * trunk_lap
        local = local_runs * branch_lap
        front = (1, 0, 0, 0, 0, main + trunk_yard)
        rear = (0, 1, 0, 0, 0, main + trunk_yard)
        branch = (0, 0, 1, 0, 0, local + branch_yard)
        if exchange == 1:
            front, branch = branch, front
        elif exchange == 2:
            rear, branch = branch, rear
        schedule.append((
            front, rear, branch,
            (0, 0, 0, 1, 0, main + local),
            (0, 0, 0, 0, 1, 2 * main + local),
        ))
    return state, tuple(schedule), ticks


def direct(state, schedule, ticks):
    if not ticks:
        return state
    plan = []
    for front, rear, branch, trains, cars in schedule:
        exchange = 1 if front[2] else 2 if rear[2] else 0
        plan.append((exchange, front[-1], rear[-1], branch[-1], trains[-1], cars[-1]))

    lead, tail, local, train_distance, car_distance = state
    for _, (exchange, a, b, c, train, car) in zip(range(ticks), cycle(plan)):
        # The offsets travel with their respective incoming vehicles.
        if exchange == 1:
            lead, local = local, lead
        elif exchange == 2:
            tail, local = local, tail
        lead += a
        tail += b
        local += c
        train_distance += train
        car_distance += car
    return lead, tail, local, train_distance, car_distance
