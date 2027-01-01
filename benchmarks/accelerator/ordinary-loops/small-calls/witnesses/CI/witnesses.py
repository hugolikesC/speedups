"""Count recording intervals whose timestamps precede an exclusive cutoff.

Times are integer microseconds. A small cutoff can still require examining
every timestamp in a fixed observation window, even if none qualify.
"""


def week_starts(finish):
    """Count one-microsecond slots starting before the cutoff in a week."""
    return sum(1 for i in range(604_800_000_000) if i < finish)


def event_starts(finish):
    """Count slots in the twelve hours before and after a trigger at zero."""
    return sum(1 for i in range(-43_200_000_000, 43_200_000_000) if i < finish)


def sample_midpoints(finish):
    """Count 250-microsecond samples by their midpoints in a single day."""
    return sum(1 for i in range(125, 86_400_000_000, 250) if i < finish)


def witnesses():
    day = 24 * 60 * 60 * 1_000_000
    week = 7 * day
    rows = []
    # Unit slots fill the intersection of the window and times below finish.
    for finish in (-1, 1, 384, week + 1):
        elapsed = min(week, max(0, finish))
        rows.append((week_starts, (finish,), {}, elapsed))

    # The cutoff is measured from the middle of the window in these cases.
    for finish in (-13, 7):
        elapsed = day // 2 + finish
        rows.append((event_starts, (), {"finish": finish}, elapsed))

    # Each full sample contributes one midpoint. In a partial sample the
    # midpoint qualifies only after more than 125 microseconds have elapsed.
    for finish in (375, 376):
        full, partial = divmod(finish, 250)
        rows.append((sample_midpoints, (finish,), {}, full + int(partial > 125)))
    return rows
