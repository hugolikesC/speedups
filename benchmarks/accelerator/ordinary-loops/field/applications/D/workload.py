"""Count extra minutes on shuttle trips between two airport terminals.

Each trip duration and the scheduled allowance are in whole minutes.
A 28-minute trip against a 25-minute allowance contributes three minutes.
Faster trips never offset delays on other trips.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    free_flow = rng.randint(14, 35)
    allowance = free_flow + rng.randint(3, 8)
    durations = []
    delay = 0
    for _ in range(n):
        # A traffic queue can affect several departures as it clears.
        if rng.randrange(12) == 0:
            delay = rng.randint(5, 18)
        durations.append(free_flow + delay + rng.randint(-2, 4))
        delay = max(0, delay - rng.randint(1, 4))
    return durations, allowance


def total(durations, allowance):
    return sum(minutes - allowance for minutes in durations if minutes > allowance)


def check(durations, allowance):
    """Subtract the minutes covered by the schedule from all travel time."""
    covered = sum(min(minutes, allowance) for minutes in durations)
    return sum(durations) - covered
