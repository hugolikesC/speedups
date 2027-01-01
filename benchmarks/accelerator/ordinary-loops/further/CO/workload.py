"""Add the costs in cents of all eligible orders for an artist's studio.

Frames and spare backing boards measure 3 by 4 decimetres. Each frame has
a 2 by 3 decimetre opening. The studio budgets plywood by net area and
tape by the length of all edges, including the opening. Each order must
meet the supplier's minimum item count and incurs one handling fee.
"""

from random import Random


def generate(seed, n, h):
    rng = Random(seed)
    max_frames = max(0, n - 1)
    max_boards = max(0, h - 1)

    # Stock the materials for a planned order, then price other mixes
    # that could be made from the same supplies.
    frames = (max_frames * rng.randint(44, 62) + 50) // 100
    boards = (max_boards * rng.randint(44, 62) + 50) // 100
    wood_dm2 = 6 * frames + 12 * boards
    tape_dm = 24 * frames + 14 * boards
    minimum = max(1, (max_frames + max_boards) * rng.randint(15, 23) // 100)
    frame_cents = rng.randint(1250, 3200)
    board_cents = rng.randint(400, 950)
    handling = rng.randint(150, 500)
    return n, h, wood_dm2, tape_dm, minimum, frame_cents, board_cents, handling


def total(frame_stop, board_stop, wood_dm2, tape_dm, minimum, frame_cents, board_cents, handling):
    cost = 0
    for frames in range(frame_stop):
        for boards in range(board_stop):
            if (
                6 * frames + 12 * boards <= wood_dm2
                and 24 * frames + 14 * boards <= tape_dm
                and frames + boards >= minimum
            ):
                cost += frames * frame_cents + boards * board_cents + handling
    return cost


def check(frame_stop, board_stop, wood_dm2, tape_dm, minimum, frame_cents, board_cents, handling):
    board_area = 3 * 4
    frame_area = board_area - 2 * 3
    board_edge = 2 * (3 + 4)
    frame_edge = board_edge + 2 * (2 + 3)

    # For each board quantity the eligible frame counts form one interval.
    cost = 0
    for boards in range(board_stop):
        first = max(0, minimum - boards)
        last = min(
            frame_stop - 1,
            (wood_dm2 - boards * board_area) // frame_area,
            (tape_dm - boards * board_edge) // frame_edge,
        )
        if first <= last:
            orders = last - first + 1
            frames = orders * (first + last) // 2
            cost += frames * frame_cents + orders * (handling + boards * board_cents)
    return cost
