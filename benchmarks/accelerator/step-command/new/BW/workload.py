"""Shift reports for a shuttle with relief crews along the route."""

from itertools import cycle, islice
from random import Random


def _leg(change, boarded, minutes, handoff):
    load = (1, 0, 0, 0, 0, change)
    if handoff:
        return (
            load,
            (0, 0, 0, 0, 0, 0),
            (0, 0, 0, 0, 0, 0),
            (0, 1, 0, 1, 0, boarded),
            (minutes, 0, 1, 0, 1, minutes * change),
        )
    return (
        load,
        (0, 1, 0, 0, 0, boarded),
        (minutes, 0, 1, 0, 0, minutes * change),
        (0, 0, 0, 1, 0, 0),
        (0, 0, 0, 0, 1, 0),
    )


def generate(seed, ticks):
    rng = Random(seed)
    loads = tuple(24 + rng.getrandbits(3) for _ in range(8))
    boards = tuple(8 + rng.getrandbits(3) for _ in range(8))
    durations = tuple(45 + rng.getrandbits(4) for _ in range(8))
    reports = 1 + rng.getrandbits(4)
    schedule = tuple(
        _leg(loads[i] - loads[i - 1], boards[i], durations[i], i in (1, 5))
        for i in range(8)
    )
    # The previous handoff was two legs ago. One pair of filed shifts
    # includes every leg once, even though the second crosses the boundary.
    minutes = tuple(load * duration for load, duration in zip(loads, durations))
    state = (
        loads[-1], sum(boards[-2:]), sum(minutes[-2:]),
        reports * sum(boards), reports * sum(minutes),
    )
    return state, schedule, ticks


def direct(state, schedule, ticks):
    aboard, boardings, rider_minutes, filed_boardings, filed_minutes = state
    # The boarding and duration terms occur in the receiving ledger's rows.
    legs = (
        (step[0][-1], step[1][-1] + step[3][-1],
         step[2][0] + step[4][0], step[3][1])
        for step in schedule
    )
    for change, boarded, minutes, handoff in islice(cycle(legs), ticks):
        aboard += change
        boardings += boarded
        rider_minutes += aboard * minutes
        if handoff:
            filed_boardings += boardings
            filed_minutes += rider_minutes
            boardings = rider_minutes = 0
    return aboard, boardings, rider_minutes, filed_boardings, filed_minutes
