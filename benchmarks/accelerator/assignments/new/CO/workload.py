"""Count recurring plant-watering appointments as calendar days close."""

from random import Random


NAMES = ("today", "tomorrow", "day2", "day3", "day4", "day5", "day6", "visits")

SOURCE = (
    "visits += today\n"
    "today, tomorrow, day2, day3, day4, day5, day6 = tomorrow, day2, day3, day4, day5, day6, today"
)


def generate(seed):
    """Build a synthetic rota and open it partway through its service history."""
    rng = Random(seed)
    # Monday is zero. Each site has a recurring set of appointment days.
    patterns = ((0, 2, 4), (1, 3), (0, 3), (1, 4), (2, 5), (0,), (3,), (5,), (6,))
    week = [0] * 7
    for _ in range(rng.randint(4, 18)):
        for day in rng.choice(patterns):
            week[day] += 1
    start = rng.randrange(7)
    visits = rng.randrange(53) * sum(week) + sum(week[:start])
    return tuple(week[start:] + week[:start]) + (visits,)


def direct(state, ticks):
    today, tomorrow, day2, day3, day4, day5, day6, visits = state
    for _ in range(ticks):
        visits += today
        today, tomorrow, day2, day3, day4, day5, day6 = tomorrow, day2, day3, day4, day5, day6, today
    return today, tomorrow, day2, day3, day4, day5, day6, visits
