"""Track blank stock and reconcile printed tickets when a roll closes."""

from itertools import cycle


def _issue(quantity):
    return (
        (1, 0, 0, 0, 0, -quantity),
        (0, 1, 0, 0, 0, 0),
        (0, 0, 1, 0, 0, quantity),
        (0, 0, 0, 1, 0, 0),
        (0, 0, 0, 0, 1, 0),
    )


def _change(quantity, replacement, tests):
    # Retire the old roll and load the staged one before issuing this batch.
    return (
        (0, 1, 0, 0, 0, -tests - quantity),
        (0, 0, 0, 0, 0, replacement),
        (0, 0, 0, 0, 0, quantity),
        (0, 0, 1, 1, 0, 0),
        (1, 0, 0, 0, 1, tests),
    )


def generate(seed, ticks):
    if type(ticks) is not int or not 0 <= ticks <= 10**15:
        raise ValueError("invalid batch count")

    # Read choices from a mixed-radix catalogue of venue profiles.
    profile = seed * 47_516_231_891 + 37_210_663_493

    def choose(count):
        nonlocal profile
        profile, choice = divmod(profile, count)
        return choice

    day_roll = 250 + 50 * choose(4)
    night_roll = 400 + 50 * choose(5)
    day_tests = 1 + choose(4)
    night_tests = 1 + choose(4)
    day_sales = day_roll - day_tests - (12 + choose(23))
    night_sales = night_roll - night_tests - (8 + choose(41))

    day_door = 60 + choose(47)
    day_reserved = day_sales - day_door
    night_door = 88 + choose(43)
    night_late = 10 + choose(22)
    night_reserved = night_sales - night_door - night_late

    # Begin after the first matinee reservations. This one batch can differ
    # by five tickets either way, within the planned spare stock.
    already_issued = day_reserved + choose(11) - 5
    prior_days = 1 + choose(24)
    previous_sales = prior_days * (day_sales + night_sales)
    previous_waste = prior_days * (day_roll + night_roll - day_sales - night_sales)
    state = (
        day_roll - day_tests - already_issued,
        night_roll,
        already_issued,
        previous_sales,
        previous_waste + day_tests,
    )
    schedule = (
        _issue(day_door),
        _change(night_reserved, day_roll, night_tests),
        _issue(night_door),
        _issue(night_late),
        _change(day_reserved, night_roll, day_tests),
    )
    return state, schedule, ticks


def direct(state, schedule, ticks):
    left, spare, issued, settled, waste = state
    batches = ((step[2][-1], step[1][-1], step[4][-1]) for step in schedule)
    for _, (quantity, replacement, tests) in zip(range(ticks), cycle(batches)):
        if replacement:
            settled += issued
            waste += left + tests
            left, spare, issued = spare - tests - quantity, replacement, quantity
        else:
            left -= quantity
            issued += quantity
    return left, spare, issued, settled, waste
