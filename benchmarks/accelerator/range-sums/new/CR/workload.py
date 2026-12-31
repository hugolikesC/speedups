"""Compare the active time of every pair of stages in an interval timer."""


def generate(seed, n):
    """Select a progression and encode its pairwise squared time gaps."""
    if type(n) is not int or not 0 <= n <= 10**12:
        raise ValueError("n must be an integer from 0 to 10**12")
    profile, count = divmod(seed, 4)
    profile, duration = divmod(profile, 7)
    _, increment = divmod(profile, 5)
    first_reps = 2 + count
    first_seconds = 15 + 5 * duration
    extra_seconds = 1 + increment

    def active(i):
        stage = ("var", i)
        reps = ("+", first_reps, stage)
        seconds = ("+", first_seconds, ("*", extra_seconds, stage))
        return "*", reps, seconds

    gap = ("-", active(0), active(1))
    return ((n,), (0, 1)), ("*", gap, gap)


def direct(bounds, expr):
    """Compute each stage duration once and visit every earlier stage."""
    _, gap, _ = expr
    _, current, _ = gap
    _, reps, duration = current
    first_reps = reps[1]
    first_seconds = duration[1]
    extra_seconds = duration[2][1]

    times = []
    total = 0
    for later in range(bounds[0][0]):
        active = (first_reps + later) * (first_seconds + extra_seconds * later)
        for earlier in range(later):
            difference = active - times[earlier]
            total += difference * difference
        times.append(active)
    return total
