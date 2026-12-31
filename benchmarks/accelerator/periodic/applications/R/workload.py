"""Whole sensor events assigned to successive time-lapse frames."""


def _step(events, capture):
    # New events arrive at the beginning of this second. The shutter fires at its end.
    if capture:
        return (
            (1, 0, 0, 0, 0, 0, 1),
            (0, 0, 0, 0, 0, 0, 0),
            (0, 0, 0, 0, 0, 0, 0),
            (0, 1, 0, 0, 0, 0, events),
            (0, 1, 0, 0, 1, 0, events),
            (0, 1, 1, 0, 0, 1, events),
        )
    return (
        (1, 0, 0, 0, 0, 0, 0),
        (0, 1, 0, 0, 0, 0, events),
        (0, 1, 1, 0, 0, 0, events),
        (0, 0, 0, 1, 0, 0, 0),
        (0, 0, 0, 0, 1, 0, 0),
        (0, 0, 0, 0, 0, 1, 0),
    )


def generate(seed, ticks):
    """Create a repeating busy and quiet cycle from a synthetic conveyor log."""
    stream = 1 + seed % 2147483646

    def draw(limit):
        nonlocal stream
        stream = stream * 48271 % 2147483647
        return stream % limit

    # The previous camera setting ran at a steady event rate before changeover.
    frames = 1 + draw(200)
    gap = 2 + draw(5)
    rate = 1 + draw(40)
    elapsed = 1 + draw(gap - 1)
    last = gap * rate
    pending = elapsed * rate
    tagged = frames * last
    state = (frames, pending, pending * (elapsed + 1) // 2,
             last, tagged, tagged * (gap + 1) // 2)

    busy = 2 + draw(3)
    quiet = busy + 1 + draw(6 - busy)
    phases = ((busy, 8 + draw(13)), (quiet, 1 + draw(4)))
    schedule = tuple(_step(base + draw(4), second == duration)
                     for duration, base in phases
                     for second in range(1, duration + 1))
    return state, schedule, ticks


def direct(state, schedule, ticks):
    """Process every second with the camera's counters held in local variables."""
    if not ticks:
        return state
    frames, pending, age, last, tagged, delay = state
    # Each arrival contributes to either the pending count or the new frame.
    plan = tuple((step[1][-1] + step[3][-1], step[0][-1]) for step in schedule)
    cycles, tail = divmod(ticks, len(plan))
    for i in range(cycles + (tail != 0)):
        steps = plan if i < cycles else plan[:tail]
        for events, capture in steps:
            pending += events
            age += pending
            if capture:
                frames += 1
                last = pending
                tagged += pending
                delay += age
                pending = age = 0
    return frames, pending, age, last, tagged, delay
