"""Throughput measurements from a free-running digitizer sample counter."""


def _schedule(stereo, mono, rise, losses):
    steps = []
    for i, lost in enumerate(losses):
        channels = 2 if i < stereo else 1
        frames = (1, 0, 0, 0, 0, rise)
        counter = (channels, 1, 0, 0, 0, -channels * lost)
        if i + 1 == stereo or i + 1 == stereo + mono:
            # Weight the finishing window and its predecessor, respectively.
            w, v = (mono, -stereo) if channels == 2 else (-stereo, mono)
            previous = (0, 0, 0, 1, 0, 0)
            latest = counter
            score = (w * channels, w, -v, v - w, 1, -w * channels * lost)
        else:
            previous = (0, 0, 1, 0, 0, 0)
            latest = (0, 0, 0, 1, 0, 0)
            score = (0, 0, 0, 0, 1, 0)
        steps.append((frames, counter, previous, latest, score))
    return tuple(steps)


def generate(seed, ticks):
    # Use a fixed sequence of integer draws, independent of Python's RNG.
    bits = seed

    def draw(width):
        nonlocal bits
        bits = (22695477 * bits + 1) & 4294967295
        return bits >> (32 - width)

    frames = 400 + draw(10)
    rise = 1 + draw(3)
    stereo = 2 + draw(2)
    mono = 2 + draw(2)
    period = stereo + mono
    losses = tuple(draw(3) for _ in range(period))
    schedule = _schedule(stereo, mono, rise, losses)

    # The rig has completed a warm-up mono window before logging begins.
    previous = 50000 + draw(17)
    latest = previous + sum(
        frames - (period - i) * rise - losses[i] for i in range(stereo, period)
    )
    state = (frames, latest, previous, latest, 0)
    return state, schedule, ticks


def direct(state, schedule, ticks):
    if not ticks:
        return state
    frames, count, previous, latest, score = state
    rise = schedule[0][0][-1]
    pattern = tuple((step[1][0], step[1][-1]) for step in schedule)
    stereo = sum(channels == 2 for channels, _ in pattern)
    period = len(pattern)
    mono = period - stereo
    position = 0
    for _ in range(ticks):
        channels, adjustment = pattern[position]
        count += channels * frames + adjustment
        frames += rise
        position += 1
        if position == stereo:
            score += mono * (count - latest) - stereo * (latest - previous)
            previous, latest = latest, count
        elif position == period:
            score += mono * (latest - previous) - stereo * (count - latest)
            previous, latest = latest, count
            position = 0
    return frames, count, previous, latest, score
