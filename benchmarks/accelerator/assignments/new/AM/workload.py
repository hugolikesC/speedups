"""Weekly pallet ledger for a panel line with a one-week cure."""

from random import Random


NAMES = (
    "run", "next_run", "curing", "ready", "quota", "started", "shipped",
    "pallet_days",
)

SOURCE = (
    "ready += curing\n"
    "curing, run, next_run = run, next_run, run\n"
    "started += curing\n"
    "ready -= quota\n"
    "shipped += quota\n"
    "pallet_days += 7 * ready"
)


def generate(seed):
    rng = Random(seed)
    quota = rng.randint(30, 160)
    swing = rng.choice((-1, 1)) * rng.randint(2, quota // 4)
    run, next_run = quota + swing, quota - swing
    # The opening load came from the previous production plan.
    margin = quota // 3
    curing = quota + rng.randint(-margin, margin)
    ready = rng.randint(quota, 3 * quota)
    # Opening balances include previous shipments and the current inventory.
    weeks = rng.randint(1, 52)
    shipped = weeks * quota
    started = shipped + ready + curing
    pallet_days = 7 * weeks * ready
    return run, next_run, curing, ready, quota, started, shipped, pallet_days


def direct(state, ticks):
    run, next_run, curing, ready, quota, started, shipped, pallet_days = state
    for _ in range(ticks):
        ready += curing
        curing, run, next_run = run, next_run, run
        started += curing
        ready -= quota
        shipped += quota
        pallet_days += 7 * ready
    return run, next_run, curing, ready, quota, started, shipped, pallet_days
