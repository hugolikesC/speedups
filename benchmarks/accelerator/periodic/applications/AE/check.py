"""Check the affine encoding against individual moves and a physical ledger."""

import sys
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def apply(state, step):
    return tuple(row[-1] + sum(row[j] * state[j] for j in range(len(state)))
                 for row in step)


def reference(state, schedule, ticks):
    for tick in range(ticks):
        state = apply(state, schedule[tick % len(schedule)])
    return state


def check_shape(spec):
    assert type(spec) is tuple and len(spec) == 3
    state, schedule, ticks = spec
    assert type(ticks) is int and 0 <= ticks <= 10**15
    assert type(state) is tuple and len(state) == 8
    assert all(type(x) is int and abs(x) <= 1_000_000 for x in state)
    assert type(schedule) is tuple and len(schedule) == 8
    for step in schedule:
        assert type(step) is tuple and len(step) == len(state)
        for row in step:
            assert type(row) is tuple and len(row) == len(state) + 1
            assert all(type(x) is int and abs(x) <= 1_000_000 for x in row)


def check_legs(state, schedule):
    # Decode the planned stops, then verify the actual trajectory and meters
    # from successive positions independently of the coefficient encoding.
    x, y, pickup = state[:3]
    clearance = pickup + schedule[0][2][-1]
    far_x = x + schedule[1][0][-1]
    far_y = y + schedule[2][1][-1]
    destination = clearance + schedule[3][2][-1]
    tare = schedule[3][3][-1]
    loaded = schedule[7][3][-1]
    assert min(x, y, far_x, far_y, pickup, destination) > 0
    assert x != far_x and y != far_y
    assert clearance > max(pickup, destination)
    assert 0 < tare < min(state[3], loaded)
    stops = (
        (x, y, clearance),
        (far_x, y, clearance),
        (far_x, far_y, clearance),
        (far_x, far_y, destination),
        (far_x, far_y, clearance),
        (x, far_y, clearance),
        (x, y, clearance),
        (x, y, pickup),
    )
    for _ in range(2):
        for i, stop in enumerate(stops):
            old = state
            state = apply(old, schedule[i])
            assert state[:3] == stop
            distance = tuple(abs(v - u) for u, v in zip(old[:3], stop))
            assert sum(v > 0 for v in distance) == 1
            for j, length in enumerate(distance):
                assert state[4 + j] == old[4 + j] + old[3] * length
            assert state[7] == old[7] + (old[3] - tare if i == 3 else 0)
            assert state[3] == (tare if i == 3 else loaded if i == 7 else old[3])


def hand_example():
    # Seed 1 starts with a 306 kg lift. Its 299 cm rise adds 91,494 kg cm.
    # Unloading subtracts the 43 kg frame from that lift, delivering 263 kg.
    # The next trip carries 305 kg including the frame.
    state, schedule, _ = generate(1, 0)
    expected = {
        0: (798, 365, 109, 306, 398808, 149640, 455880, 524),
        1: (798, 365, 408, 306, 398808, 149640, 547374, 524),
        2: (225, 365, 408, 306, 574146, 149640, 547374, 524),
        3: (225, 150, 408, 306, 574146, 215430, 547374, 524),
        4: (225, 150, 52, 43, 574146, 215430, 656310, 787),
        5: (225, 150, 408, 43, 574146, 215430, 671618, 787),
        6: (798, 150, 408, 43, 598785, 215430, 671618, 787),
        7: (798, 365, 408, 43, 598785, 224675, 671618, 787),
        8: (798, 365, 109, 305, 598785, 224675, 684475, 787),
        12: (225, 150, 52, 43, 773550, 290250, 884250, 1049),
        16: (798, 365, 109, 305, 798189, 299495, 912415, 1049),
    }
    for ticks, target in expected.items():
        assert direct(state, schedule, ticks) == target
        assert reference(state, schedule, ticks) == target


def check_case(seed, ticks):
    args = generate(seed, ticks)
    check_shape(args)
    state, schedule, supplied = args
    assert supplied == ticks
    assert args == generate(seed, ticks)
    assert generate(seed, 10**15) == (state, schedule, 10**15)
    check_legs(state, schedule)
    actual = direct(*args)
    assert type(actual) is tuple and all(type(v) is int for v in actual)
    assert actual == reference(*args), (seed, ticks, actual)
    return schedule[1][0][-1] > 0, schedule[2][1][-1] > 0


if __name__ == "__main__":
    hand_example()
    rng = Random(81239)
    signs = set()
    for _ in range(256):
        signs.add(check_case(rng.randrange(-10**18, 10**18), rng.randrange(113)))
    assert len(signs) == 4
    for seed in (0, -1, 10**90 + 7, -10**70 - 15):
        for ticks in range(17):
            check_case(seed, ticks)
    print("Passed 256 random cases, 68 boundary cases and 11 manual checkpoints.")
