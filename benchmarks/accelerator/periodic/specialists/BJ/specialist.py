"""Closed inventory balances from weekly flows and their first moments."""


def advance(state, schedule, ticks):
    if not ticks:
        return state

    dock, shelf, staged, received, sent, nights = state
    period = len(schedule)
    weeks, tail = divmod(ticks, period)
    stock = dock + shelf

    # Day i occurs weeks times, plus once if it lies in the final prefix.
    # Collect the amount, net change and position-weighted net change.
    incoming = net = moment = 0
    extra_in = extra_net = extra_moment = 0
    for i, step in enumerate(schedule, 1):
        arrival = step[0][-1]
        change = arrival - step[2][-1]
        incoming += arrival
        net += change
        moment += i * change
        if i == tail:
            extra_in, extra_net, extra_moment = incoming, net, moment
            if not weeks:
                break

    receipts = weeks * incoming + extra_in
    total_net = weeks * net + extra_net
    # Each change contributes on all later nights. The weekly drift term
    # vanishes on balanced schedules, but also handles signed imbalances.
    exposure = tail * total_net - weeks * moment - extra_moment
    if weeks and net:
        exposure += period * weeks * (weeks + 1) // 2 * net

    last = schedule[tail - 1]
    end_dock = last[0][-1]
    end_staged = last[2][-1]
    return (
        end_dock,
        stock + total_net - end_dock,
        end_staged,
        received + receipts,
        sent + staged + receipts - total_net - end_staged,
        nights + ticks * stock + receipts + exposure,
    )
