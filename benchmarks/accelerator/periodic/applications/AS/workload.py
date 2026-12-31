"""A repeating assembly and inspection roster with overnight tray buffers."""

from itertools import cycle, islice
from random import Random


def _day(receipts, incoming_days, assembly, inspection, setup):
    """Processing rates are labor minutes per tray. Zero means changeover."""
    run_a = int(assembly != 0)
    run_i = int(inspection != 0)
    hold_a = 1 - run_a
    hold_i = 1 - run_i
    # Kits, inspection queue, their two aggregate ages, trays released,
    # aggregate age at release, labor minutes.
    return (
        (hold_a, 0, 0, 0, 0, 0, 0, receipts),
        (run_a, hold_i, 0, 0, 0, 0, 0, 0),
        (hold_a, 0, hold_a, 0, 0, 0, 0, incoming_days),
        (run_a, hold_i, run_a, hold_i, 0, 0, 0, 0),
        (0, run_i, 0, 0, 1, 0, 0, 0),
        (0, run_i, 0, run_i, 0, 1, 0, 0),
        (assembly, inspection, 0, 0, 0, 0, 1, setup),
    )


def generate(seed, ticks):
    """Return a fixed roster and opening balances, independent of the horizon."""
    rng = Random(0 if seed is None else seed)

    def draw(low, high):
        # One fixed-width integer draw per parameter, including endpoints.
        return low + ((rng.getrandbits(32) * (high - low + 1)) >> 32)

    length = draw(5, 9)
    assembly_stop = draw(0, length - 1)
    inspection_stop = (assembly_stop + draw(2, length - 2)) % length
    assembly = draw(12, 18)
    inspection = draw(6, 9)
    setup_a = 15 * draw(12, 24)
    setup_i = 15 * draw(10, 20)

    kits, queued, released = draw(5, 10), draw(5, 10), draw(12, 36)
    kit_days = kits + draw(0, kits)
    queue_days = 2 * queued + draw(0, queued)
    lead_days = 3 * released + draw(0, released)
    labor = (released + queued) * assembly + released * inspection
    state = (kits, queued, kit_days, queue_days, released, lead_days, labor)

    days = []
    for day in range(length):
        receipts = draw(5, 10)
        # Kits arriving at close have spent one or two days in preparation.
        age = receipts + draw(0, receipts)
        if day == assembly_stop:
            days.append(_day(receipts, age, 0, inspection, setup_a))
        elif day == inspection_stop:
            days.append(_day(receipts, age, assembly, 0, setup_i))
        else:
            days.append(_day(receipts, age, assembly, inspection, 0))
    return state, tuple(days), ticks


def direct(state, schedule, ticks):
    """Move actual opening batches one working day at a time."""
    if not ticks:
        return state
    kits, queued, kit_days, queue_days, released, lead_days, labor = state
    # Cycle retains only the five needed constants from each visited day.
    shifts = ((s[0][-1], s[2][-1], s[6][0], s[6][1], s[6][-1]) for s in schedule)
    for receipts, age, assembly, inspection, setup in islice(cycle(shifts), ticks):
        if not setup:
            released += queued
            lead_days += queue_days + queued
            labor += assembly * kits + inspection * queued
            kits, queued, kit_days, queue_days = receipts, kits, age, kit_days + kits
        elif not assembly:
            released += queued
            lead_days += queue_days + queued
            labor += setup + inspection * queued
            kit_days += kits + age
            kits += receipts
            queued = queue_days = 0
        else:
            labor += setup + assembly * kits
            queue_days += queued + kit_days + kits
            queued += kits
            kits, kit_days = receipts, age
    return kits, queued, kit_days, queue_days, released, lead_days, labor
