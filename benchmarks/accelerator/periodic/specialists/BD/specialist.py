"""Exact duplex print totals from phase counts and initial batch corrections."""


def advance(state, schedule, ticks):
    if not ticks:
        return state
    feed, drying, ready, done, cyan, magenta, yellow, black = state
    if ticks == 1:
        load, proof, _, _, c, m, y, k = schedule[0]
        return (
            load[8], feed + proof[8], drying, done + ready,
            cyan + c[0] * feed + c[2] * ready + c[8],
            magenta + m[0] * feed + m[2] * ready + m[8],
            yellow + y[0] * feed + y[2] * ready + y[8],
            black + k[0] * feed + k[2] * ready + k[8],
        )

    # Use distinct phase positions for all three startup corrections.
    # Repeating a shorter schedule leaves the infinite sequence unchanged.
    if len(schedule) < 3:
        schedule = schedule * 3
    period = len(schedule)
    cycles, tail = divmod(ticks, period)

    # For a periodic stream, the front uses the previous slot's load.
    # The back uses the load three slots earlier, adjusted for its proofs.
    excess = feed - schedule[-1][0][8]
    initial = (
        ready - schedule[-3][0][8] - schedule[-2][1][8],
        drying - schedule[-2][0][8] - schedule[-1][1][8],
        excess,
    )

    # Each entry aggregates all visits to a phase. No queue state is
    # advanced in this loop, even for an incomplete first period.
    for i in range(period if cycles else tail):
        visits = cycles + (i < tail)
        fronts = visits * schedule[i - 1][0][8]
        backs = visits * (schedule[i - 3][0][8] + schedule[i - 2][1][8])
        if i == 0:
            fronts += excess
        if i < 3:
            backs += initial[i]
        _, _, _, _, c, m, y, k = schedule[i]
        done += backs
        cyan += c[0] * fronts + c[2] * backs + c[8] * visits
        magenta += m[0] * fronts + m[2] * backs + m[8] * visits
        yellow += y[0] * fronts + y[2] * backs + y[8] * visits
        black += k[0] * fronts + k[2] * backs + k[8] * visits

    final_feed = schedule[tail - 1][0][8]
    final_drying = schedule[tail - 2][0][8] + schedule[tail - 1][1][8]
    final_ready = (feed + schedule[0][1][8] if ticks == 2 else
                   schedule[tail - 3][0][8] + schedule[tail - 2][1][8])
    return final_feed, final_drying, final_ready, done, cyan, magenta, yellow, black
