"""Monthly ledger for three equal principal instalments per advance."""

from random import Random


NAMES = (
    "one_left", "two_left", "three_left", "next_part",
    "step_up", "balance", "repaid", "fee_cents",
)

SOURCE = (
    "fee_cents += balance\n"
    "repaid += one_left + two_left + three_left\n"
    "one_left, two_left, three_left = two_left, three_left, next_part\n"
    "balance = one_left + 2 * two_left + 3 * three_left\n"
    "next_part += step_up"
)


def generate(seed):
    """Start a reporting period with three outstanding groups of advances."""
    rng = Random(seed)
    next_part = rng.randint(1200, 48000)
    step_up = rng.randint(0, next_part // 100)
    spread = next_part // 4
    one_left, two_left, three_left = (
        next_part + rng.randint(-spread, spread) for _ in range(3)
    )
    balance = one_left + 2 * two_left + 3 * three_left
    return one_left, two_left, three_left, next_part, step_up, balance, 0, 0


def direct(state, ticks):
    one_left, two_left, three_left, next_part, step_up, balance, repaid, fee_cents = state
    for _ in range(ticks):
        fee_cents += balance
        repaid += one_left + two_left + three_left
        one_left, two_left, three_left = two_left, three_left, next_part
        balance = one_left + 2 * two_left + 3 * three_left
        next_part += step_up
    return one_left, two_left, three_left, next_part, step_up, balance, repaid, fee_cents
