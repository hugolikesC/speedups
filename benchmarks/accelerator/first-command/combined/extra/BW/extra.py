"""Lighting energy for opening checks and cart time for archive intakes."""

from random import Random as _Random


def _lighting(seed):
    rng = _Random(seed)
    first = rng.randint(1, 3)
    last = first + rng.randint(2, 9)
    older, led = rng.randint(40, 65), rng.randint(9, 18)
    partition, delay = rng.randint(4, 16), rng.randint(3, 9)
    check, walk = rng.randint(15, 40), rng.randint(1, 5)
    return first, last, older, led, partition, delay, check, walk


def curve(seed, n):
    """Total joules for one independent climate logger check at each rack."""
    first, last, older, led, partition, delay, check, walk = _lighting(seed)
    # One contiguous bank retains older lamps, including both end racks.
    watts = ("if", "<=", 1, -first - last, first * last, older, led)
    # The lamp stays on from dispatch until return to the desk.
    travel = ("*", 2 * walk, "x")
    doors = ("if", ">=", 0, 1, -partition, 2 * delay, 0)
    seconds = ("+", ("+", travel, doors), check)
    return n, ("*", watts, seconds)


def curve_direct(seed, n):
    """Count watt-seconds for each visit, including both partition crossings."""
    first, last, older, led, partition, delay, check, walk = _lighting(seed)
    energy = 0
    for rack in range(n):
        power = older if first <= rack <= last else led
        outbound = walk * rack
        if rack >= partition:
            outbound += delay
        energy += power * (outbound + check + outbound)
    return energy


def _intake(seed):
    rng = _Random(seed)
    boxes, growth = rng.randint(6, 24), rng.randint(1, 4)
    capacity = rng.randint(8, 14)
    handle, turn, stride = rng.randint(5, 12), rng.randint(20, 45), rng.randint(2, 6)
    return boxes, growth, capacity, handle, turn, stride


def rounded(seed, n):
    """Cart operation in seconds for growing deliveries to successive bays."""
    boxes, growth, capacity, handle, turn, stride = _intake(seed)
    # Each bay gets its own delivery. A partial cart still makes a full trip.
    # Each box needs handling and each trip pays a turnaround plus travel.
    c = (handle * boxes, handle * growth, turn, 0, 2 * stride, 0, 0, 0, 0, 0)
    return n, growth, boxes + capacity - 1, capacity, c


def rounded_direct(seed, n):
    """Count full loads and any last partial load separately for each bay."""
    boxes, growth, capacity, handle, turn, stride = _intake(seed)
    elapsed = 0
    for bay in range(n):
        loads, leftover = divmod(boxes, capacity)
        if leftover:
            loads += 1
        elapsed += boxes * handle + loads * (turn + 2 * bay * stride)
        boxes += growth
    return elapsed
