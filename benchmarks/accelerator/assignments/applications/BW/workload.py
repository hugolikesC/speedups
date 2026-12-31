"""A postcard shop replaces each shift's paper use two shifts later."""

from random import Random


NAMES = ("stock", "due_today", "due_next", "lots", "growth", "cards", "waste")
SOURCE = """stock += due_today
due_today, due_next = due_next, 128 * lots + 6
stock -= due_next
cards += 500 * lots
waste += due_next - 125 * lots
lots += growth"""


def generate(seed):
    rng = Random(seed)
    # The opening ledger includes two completed shifts awaiting deliveries.
    older = rng.randint(1, 30)
    recent = rng.randint(1, 30)
    due_today = 128 * older + 6
    due_next = 128 * recent + 6
    stock = 500 * rng.randint(18, 60) - due_today - due_next
    lots = rng.randint(1, 30)
    growth = rng.randint(0, 2)
    cards = 500 * (older + recent)
    waste = 3 * (older + recent) + 12
    return stock, due_today, due_next, lots, growth, cards, waste


def direct(state, ticks):
    stock, due_today, due_next, lots, growth, cards, waste = state
    for _ in range(ticks):
        stock += due_today
        due_today, due_next = due_next, 128 * lots + 6
        stock -= due_next
        cards += 500 * lots
        waste += due_next - 125 * lots
        lots += growth
    return stock, due_today, due_next, lots, growth, cards, waste
