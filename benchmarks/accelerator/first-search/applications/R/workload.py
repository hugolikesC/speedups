"""Search warehouse receiving logs for delivery statuses at specific docks.

Each excerpt starts with a truck docking and follows its pallets. The watch
list mixes routine steps, occasional handling problems and refrigerated
freight checks. This shift receives only dry goods, so the last group is
absent even at busy docks.
"""

from random import Random


_ARRIVAL = ("DOCKED", "SEAL_CHECKED", "UNLOADING")
_PALLET = ("SCANNED", "COUNTED", "STAGED")
_EXCEPTIONS = ("SCAN_RETRY", "LABEL_REPRINT", "RECOUNT", "WRAP_REPAIR", "CARTON_CHECK")
_COLD = ("TEMPERATURE_OK", "TEMPERATURE_HOLD", "CHILLER_CHECK", "FREEZER_TRANSFER")


def _excerpt(rng, load, dock, length):
    clock = rng.randrange(6 * 3600, 18 * 3600)
    log = bytearray()
    # Pallet zero denotes events for the entire load. Each line alone
    # occupies over 40 bytes, so this also bounds the number of pallets.
    for pallet in range(length // 40 + 1):
        if pallet == 0:
            events = _ARRIVAL
        elif rng.randrange(5) == 0:
            events = (_PALLET[0], rng.choice(_EXCEPTIONS), *_PALLET[1:])
        else:
            events = _PALLET
        for status in events:
            hour, rest = divmod(clock, 3600)
            minute, second = divmod(rest, 60)
            line = (
                f"{hour:02d}:{minute:02d}:{second:02d} load={load:06d} "
                f"pallet={pallet:02d} dock={dock:02d} status={status}\n"
            )
            log.extend(line.encode("ascii"))
            clock += rng.randint(5, 40)
        if len(log) >= length:
            break
    return bytes(log[:length])


def generate(seed, count, length, terms):
    rng = Random(seed)
    docks = list(range(1, 25))
    rng.shuffle(docks)
    first_load = rng.randrange(100000, 900000)
    files = tuple(
        _excerpt(rng, first_load + i, docks[i % len(docks)], length)
        for i in range(count)
    )

    active = docks[:count]
    quarter = terms // 4
    words = []
    for statuses, quota in (
        (_ARRIVAL + _PALLET, terms - 2 * quarter),
        (_EXCEPTIONS, quarter),
        (_COLD, quarter),
    ):
        choices = [
            f"dock={dock:02d} status={status}".encode("ascii")
            for dock in active
            for status in statuses
        ]
        words.extend(rng.sample(choices, quota))
    rng.shuffle(words)
    return files, tuple(words)
