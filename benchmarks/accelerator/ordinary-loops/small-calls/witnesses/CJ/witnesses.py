"""Count settings for two delay timers connected in series.

Each timer accepts a whole number of nanoseconds from zero up to but
excluding one second. The combined delay must be strictly below k
nanoseconds. Even a one-nanosecond deadline leaves both ranges intact.
"""


def timer_settings(k):
    return sum(
        1
        for i in range(1_000_000_000)
        for j in range(1_000_000_000)
        if i + j < k
    )


def witnesses():
    # Every deadline fits both ranges. For each total delay s below k,
    # the first timer can read 0 through s and the second must read s - i.
    # The diagonals therefore contribute 1 + 2 + ... + k settings.
    deadlines = (0, 1, 2, 383, 384, 385, 999_999_999, 1_000_000_000)
    rows = []
    for k in deadlines:
        expected = k * (k + 1) // 2
        if k % 2:
            rows.append((timer_settings, (), {"k": k}, expected))
        else:
            rows.append((timer_settings, (k,), {}, expected))
    return rows
