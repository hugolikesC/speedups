"""A roll-fed label press alternating between two die layouts."""

from itertools import cycle, islice
from random import Random


def generate(seed, ticks):
    """Return the opening counters, repeating run sheet and requested horizon."""
    if type(ticks) is not int or not 0 <= ticks <= 10**15:
        raise ValueError("ticks outside the supported range")
    draw = Random(seed).getrandbits

    # One repeat spans the web and yields one label per lane.
    small_lanes, wide_lanes = 3 + draw(2), 1 + draw(1)
    small_gap, wide_gap = 2 + draw(2), 3 + draw(2)
    small_pitch = 25 + draw(4) + small_gap
    wide_pitch = 64 + draw(5) + wide_gap

    # The press already ran two batches before the reporting window.
    past_small, past_wide, leaders = 50 + draw(8), 30 + draw(7), 600 + draw(9)
    state = (
        100 + draw(9), 20 + draw(8),
        past_small * small_lanes + past_wide * wide_lanes,
        leaders + past_small * small_pitch + past_wide * wide_pitch,
        leaders + past_small * small_gap + past_wide * wide_gap,
    )

    patterns = ("SW", "SSW", "WSSW", "SSWSW", "SWSWWS", "WWSSWSW",
                "SWWSWSWW", "SSWSWWSSWW")
    order = patterns[draw(3)]
    previous = order[-1]
    schedule = []
    for active in order:
        # Requests received after the cutoff wait for a subsequent run.
        new_small, new_wide = 64 + draw(8), 24 + draw(7)
        leader = 300 + draw(10) if active != previous else 40 + draw(6)
        if active == "S":
            step = (
                (0, 0, 0, 0, 0, new_small),
                (0, 1, 0, 0, 0, new_wide),
                (small_lanes, 0, 1, 0, 0, 0),
                (small_pitch, 0, 0, 1, 0, leader),
                (small_gap, 0, 0, 0, 1, leader),
            )
        else:
            step = (
                (1, 0, 0, 0, 0, new_small),
                (0, 0, 0, 0, 0, new_wide),
                (0, wide_lanes, 1, 0, 0, 0),
                (0, wide_pitch, 0, 1, 0, leader),
                (0, wide_gap, 0, 0, 1, leader),
            )
        schedule.append(step)
        previous = active
    return state, tuple(schedule), ticks


def _runs(schedule):
    """Decode each visited run once, in sheet order."""
    for small, wide, finished, paper, waste in schedule:
        active = small[0]  # Zero clears the small queue, one clears the wide queue.
        yield (active, small[-1], wide[-1], finished[active], paper[active],
               waste[active], paper[-1])


def direct(state, schedule, ticks):
    small, wide, finished, paper, waste = state
    runs = islice(cycle(_runs(schedule)), ticks)
    for active, add_small, add_wide, lanes, pitch, gap, leader in runs:
        if active:
            repeats = wide
            small += add_small
            wide = add_wide
        else:
            repeats = small
            small = add_small
            wide += add_wide
        finished += lanes * repeats
        paper += leader + pitch * repeats
        waste += leader + gap * repeats
    return small, wide, finished, paper, waste
