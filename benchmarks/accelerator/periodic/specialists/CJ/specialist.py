"""Closed sums for the checkpoint and missed-beat scoring schedule."""


def advance(state, schedule, ticks):
    if not ticks:
        return state

    score, streak, pending = state
    length = len(schedule)
    checkpoint = 2 if schedule[1][0][2] else 3  # one-based hit number
    periods, tail = divmod(ticks, length)
    payouts = periods + (tail >= checkpoint)

    # Read the base awards once. The offset has one extra point per payout.
    if periods:
        offsets = [step[0][3] for step in schedule]
        score += periods * sum(offsets) + sum(offsets[:tail]) - payouts
    else:
        score += sum(step[0][3] for step in schedule[:tail]) - payouts

    if not payouts:
        bonus = ticks * (2 * streak + ticks + 1) // 2
        return score, streak + ticks, pending + bonus

    if ticks >= length - 1 and not schedule[-2][1][3]:
        # The first checkpoint sees the supplied counters. Every later one
        # receives exactly one hit after the miss plus the checkpoint prefix.
        recurring = (checkpoint + 1) * (checkpoint + 2) // 2
        score += pending + checkpoint * (2 * streak + checkpoint + 1) // 2
        score += (payouts - 1) * recurring
        if tail == length - 1:
            return score, 0, 0
        streak = 1 + tail
        pending = streak * (streak + 1) // 2
        if tail >= checkpoint:
            pending -= recurring
        return score, streak, pending

    # With no miss yet, every bonus through the last checkpoint was paid.
    last = (payouts - 1) * length + checkpoint
    paid = last * (2 * streak + last + 1) // 2
    earned = ticks * (2 * streak + ticks + 1) // 2
    return score + pending + paid, streak + ticks, earned - paid
