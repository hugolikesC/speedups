"""Signed guide wear allowance for a motorized focus lens sweep."""


def generate(seed, n):
    """Build a sweep with a fixed pitch, spring position and speed bands."""
    if not 0 <= n <= 10**15:
        raise ValueError("unsupported sweep length")

    # Select fixture dimensions and scoring rates from integer digits.
    code = 35_172_127_519 * seed + 2317
    code, pitch_index = divmod(code, 7)
    code, rest_index = divmod(code, 201)
    code, preload_index = divmod(code, 41)
    code, medium_index = divmod(code, 2)
    code, fast_index = divmod(code, 3)
    code, first_percent = divmod(code, 16)
    code, extra_percent = divmod(code, 11)
    code, budget_index = divmod(code, 301)
    _, end_index = divmod(code, 451)
    pitch = 2 + pitch_index
    neutral = 25 + rest_index
    preload = 10 + preload_index
    medium = 2 + medium_index
    fast = 4 + fast_index
    allowance = 100 + budget_index
    end_charge = 50 + end_index

    # The integer drive request peaks halfway through the sweep.
    last = max(0, n - 1)
    peak = last * last // 4
    low = 1 + peak * (25 + first_percent) // 100
    high = low + 1 + peak * (30 + extra_percent) // 100
    speed = ("if", ">=", -1, last, -high, fast,
             ("if", ">=", -1, last, -low, medium, 1))

    position = ("*", pitch, "x")
    deviation = ("if", "<", 0, pitch, -neutral,
                 ("-", neutral, position), ("-", position, neutral))
    load = ("+", preload, deviation)
    excess_rate = ("-", ("*", load, speed), allowance)
    endpoint = ("if", "==", 1, -last, 0, end_charge, 0)
    return n, ("+", ("*", pitch, excess_rate), endpoint)


def direct(n, expr):
    """Add one score per travel increment using the generated formula."""
    if not n:
        return 0
    _, movement, endpoint = expr
    _, pitch, excess_rate = movement
    _, weighted, allowance = excess_rate
    _, load, speed = weighted
    _, preload, deviation = load
    neutral = -deviation[4]
    _, _, _, last, negative_high, fast, lower_band = speed
    high = -negative_high
    low = -lower_band[4]
    medium, slow = lower_band[5:]
    end_charge = endpoint[5]

    total = 0
    for x in range(n):
        request = x * (last - x)
        factor = fast if request >= high else medium if request >= low else slow
        total += factor * (preload + abs(pitch * x - neutral))

    # Each distinct endpoint is charged once, even in a one-step sweep.
    return pitch * (total - n * allowance) + (1 if n == 1 else 2) * end_charge
