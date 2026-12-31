"""Exact stock projections for alternating deliveries and linear demand."""


def advance(state, ticks):
    balance, today, tomorrow, demand, growth, requested, unit_days = state
    # The two-day mean is integral because each carton holds twelve units.
    net = 6 * (today + tomorrow) - demand
    swing = 6 * (today - tomorrow)
    pairs = ticks * (ticks - 1) // 2
    extra = pairs * growth

    # Sum closing balances, including the first delivery on each odd day.
    unit_days += (ticks * balance + (pairs + ticks) * net
                  + ((ticks + 1) // 2) * swing - (ticks + 1) * extra // 3)
    balance += ticks * net - extra
    if ticks & 1:
        balance += swing
        today, tomorrow = tomorrow, today
    requested += ticks * demand + extra
    demand += ticks * growth
    return balance, today, tomorrow, demand, growth, requested, unit_days
