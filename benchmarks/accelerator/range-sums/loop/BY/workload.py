"""Elapsed metronome time for a drummer's progressive warmup, in milliseconds."""


SOURCE = "sum((count_in + bar_beats * (level + 1)) * (target_ms + step_ms * (2 * level - setting)) for session in range(n) for level in range(session + 1) for setting in range(2 * level + 1))"


def generate(seed, n):
    if type(n) is not int or not 0 <= n <= 10**12:
        raise ValueError("expected a session count from 0 through 10**12")
    # Cycle through combinations of meter, count-in and metronome settings.
    profile = 73 * seed + 19
    return {
        "n": n,
        "count_in": (1, 2, 4)[(profile // 4) % 3],
        "bar_beats": (2, 3, 4, 6)[profile % 4],
        "target_ms": 400 + 25 * ((profile // 12) % 9),
        "step_ms": 5 + 5 * ((profile // 108) % 4),
    }


def direct(params):
    n = params["n"]
    count_in = params["count_in"]
    bar_beats = params["bar_beats"]
    target_ms = params["target_ms"]
    step_ms = params["step_ms"]
    return sum(
        (count_in + bar_beats * (level + 1)) * (target_ms + step_ms * (2 * level - setting))
        for session in range(n)
        for level in range(session + 1)
        for setting in range(2 * level + 1)
    )


def specialist(params):
    n = params["n"]
    if n == 0:
        return 0
    beats = params["bar_beats"]
    initial = params["count_in"] + beats
    target = params["target_ms"]
    step = params["step_ms"]

    # At level j the mean setting lasts (initial + beats*j)*(target + step*j)
    # milliseconds. Its constant, linear and quadratic coefficients follow.
    fixed = initial * target
    linear = initial * step + beats * target
    quadratic = beats * step

    # Each level occurs in n-j sessions with 2*j+1 settings each time.
    # Sum the three powers against that weight with a common denominator.
    # Equivalently, the second central difference in n gives the new
    # level alone, (2*n+1)*(fixed + n*linear + n*n*quadratic).
    return n * (n + 1) * (
        10 * (2 * n + 1) * fixed
        + (n - 1) * (10 * (n + 1) * linear + (3 * n + 4) * (2 * n - 1) * quadratic)
    ) // 60
