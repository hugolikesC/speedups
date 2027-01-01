"""An empty loop can skip bad arithmetic, but its range must still be valid."""


def label_offsets(n, pitch):
    """The first offset is negative before reduction, if it is ever read."""
    return sum((5 * i - 3) % pitch for i in range(n))


def service_charge(n, period, cutoff):
    """Even a cutoff of zero must evaluate each visited remainder."""
    total = 0
    for i in range(n):
        if (3 * i + 1) % period < cutoff:
            total += 2 * i + 7
    return total


def sampled_slots(start, stop, step, width):
    """Invalid steps fail before the first generator item can be requested."""
    return sum((i - 2) % width for i in range(start, stop, step))


def spare_capacity(start, stop, step, width, price):
    """A zero price cannot suppress a remainder on a visited row."""
    total = 0
    for i in range(start, stop, step):
        total += price * ((-i) % width)
    return total


def tray_checks(trays, slots, step, width):
    """An empty outer range leaves the inner step unchecked."""
    total = 0
    for tray in range(trays):
        for slot in range(0, slots, step):
            total += (tray + slot) % width
    return total


def counted_lots(start, stop, step, size, log):
    """A failed division can leave a record of the first visit."""
    total = 0
    for i in range(start, stop, step):
        log.append(i)
        total += i // size + i % size
    return total


def cases():
    yield label_offsets, (0, 0), {}
    yield label_offsets, (-3, None), {}
    yield label_offsets, (1, 0), {}
    yield label_offsets, (1, None), {}
    yield label_offsets, (1, 5), {}
    yield label_offsets, (503, 11), {}
    yield service_charge, (0, 0, 0), {}
    yield service_charge, (1, 0, 0), {}
    yield service_charge, (0, [], 2), {}
    yield service_charge, (1, [], 2), {}
    yield service_charge, (27, 7), {"cutoff": 0}
    yield service_charge, (517, 7), {"cutoff": 3}
    for step in (1, -1, 0, False, None, 1.0):
        yield sampled_slots, (7, 7, step, 0), {}
    yield sampled_slots, (3, 9, -1, 0), {}
    yield sampled_slots, (9, 3, 1, None), {}
    yield sampled_slots, (7, 6, -1, 0), {}
    yield sampled_slots, (6, -8, -3, 5), {}
    yield sampled_slots, (4, 4, 0, 5), {}
    for trays in (0, 1):
        yield tray_checks, (trays, 0, 0, 0), {}
        yield tray_checks, (trays, 0, None, 3), {}
        yield tray_checks, (trays, 0, 1, 0), {}
        yield tray_checks, (trays, 1, 1, 0), {}
    yield tray_checks, (4, 7, 2, 5), {}
    yield counted_lots, (5, 5, 0, 0, []), {}
    yield counted_lots, (5, 5, 1, 0, []), {}
    yield counted_lots, (5, 6, 1, 0, []), {}
    yield counted_lots, (5, -2, -2, 3, []), {}
    yield spare_capacity, (2, 1, 1, 0, 0), {}
    yield spare_capacity, (2, 1, 0, 0, 0), {}
    yield spare_capacity, (2, 1, -1, 0, 0), {}
    yield spare_capacity, (2, 8, 2, 5, 3), {}
