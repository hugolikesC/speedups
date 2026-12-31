"""Reserve board time for an expanding round-robin chess club."""


def generate(seed, n):
    """Choose a time-control policy and return the loop bounds and slot cost."""
    if type(n) is not int or not 0 <= n <= 10**12:
        raise ValueError("n must be an integer from 0 to 10**12")
    # An integer selects a combination of four independent policy options.
    options, minutes = divmod(seed, 7)
    options, growth = divmod(options, 4)
    options, handicap = divmod(options, 5)
    _, changeover = divmod(options, 5)
    starting_seconds = 60 * (3 + minutes)
    weekly_increase = 15 * (1 + growth)
    seconds_per_place = 5 * (1 + handicap)
    reset_seconds = 30 + 15 * changeover

    # The second index is the weaker player's rank, with zero strongest.
    bounds = ((n,), (2, 1), (0, 0, 1))
    clock = ("+", starting_seconds, ("*", weekly_increase, ("var", 0)))
    regular = ("+", reset_seconds, ("*", 2, clock))
    extra = ("*", seconds_per_place, ("-", ("var", 1), ("var", 2)))
    return bounds, ("+", regular, extra)


def direct(bounds, expr):
    """Charge one slot per game, including both clocks and the board reset."""
    (weeks,), (opening_size, new_players), _ = bounds
    _, regular, extra = expr
    _, reset, paired = regular
    _, players, clock = paired
    _, start, increase = clock
    gain = increase[1]
    bonus = extra[1]

    seconds = 0
    for week in range(weeks):
        common = reset + players * (start + week * gain)
        for weaker in range(opening_size + week * new_players):
            for stronger in range(weaker):
                seconds += common + bonus * (weaker - stronger)
    return seconds
