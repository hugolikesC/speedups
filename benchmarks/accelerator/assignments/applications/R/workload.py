"""A stock ledger with alternating deliveries and growing daily demand."""

from random import Random


NAMES = ("balance", "today_cartons", "next_cartons", "demand", "growth", "requested", "unit_days")
SOURCE = (
    "balance += 12 * today_cartons - demand\n"
    "requested += demand\n"
    "unit_days += balance\n"
    "demand += growth\n"
    "today_cartons, next_cartons = next_cartons, today_cartons"
)


def generate(seed):
    """Open a reporting period with up to one day of orders outstanding."""
    draw = Random(seed).randint
    today_cartons = draw(10, 28)
    next_cartons = draw(0, 8)
    if draw(0, 1):
        today_cartons, next_cartons = next_cartons, today_cartons
    demand = 6 * (today_cartons + next_cartons) + draw(-20, 20)
    growth = draw(0, 4)
    balance = draw(-demand, 5 * demand)
    return balance, today_cartons, next_cartons, demand, growth, 0, 0


def direct(state, ticks):
    balance, today_cartons, next_cartons, demand, growth, requested, unit_days = state
    for _ in range(ticks):
        balance += 12 * today_cartons - demand
        requested += demand
        unit_days += balance
        demand += growth
        today_cartons, next_cartons = next_cartons, today_cartons
    return balance, today_cartons, next_cartons, demand, growth, requested, unit_days
