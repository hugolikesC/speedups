"""Carton counts and cumulative time on a four-section conveyor."""

from random import Random


NAMES = (
    "infeed", "scan", "seal", "outfeed",
    "lot_now", "lot_next", "shipped", "carton_seconds",
)

SOURCE = (
    "carton_seconds += 15 * (infeed + scan + seal + outfeed)\n"
    "shipped += outfeed\n"
    "infeed, scan, seal, outfeed = lot_now, infeed, scan + 2, seal\n"
    "lot_now, lot_next = lot_next, lot_now"
)


def generate(seed):
    """Snapshot after a steady run and four variable main deliveries."""
    rng = Random(seed)
    cycles = rng.randint(4, 1200)
    prior_lot = rng.randint(0, 10)
    infeed, scan, main_seal, main_out = (rng.randint(0, 10) for _ in range(4))
    lot_now, lot_next = rng.randint(0, 10), rng.randint(0, 10)

    # Shipped main and side cartons have spent four and two cycles on
    # the belt. Loaded cartons have only accrued their elapsed cycles.
    main_shipped = (cycles - 4) * prior_lot
    side_shipped = (cycles - 2) * 2
    elapsed = scan + 2 * main_seal + 3 * main_out + 2
    carton_seconds = 15 * (4 * main_shipped + 2 * side_shipped + elapsed)
    return (
        infeed, scan, main_seal + 2, main_out + 2, lot_now, lot_next,
        main_shipped + side_shipped, carton_seconds,
    )


def direct(state, ticks):
    infeed, scan, seal, outfeed, lot_now, lot_next, shipped, carton_seconds = state
    for _ in range(ticks):
        carton_seconds += 15 * (infeed + scan + seal + outfeed)
        shipped += outfeed
        infeed, scan, seal, outfeed = lot_now, infeed, scan + 2, seal
        lot_now, lot_next = lot_next, lot_now
    return infeed, scan, seal, outfeed, lot_now, lot_next, shipped, carton_seconds
