"""Thermal transfer label runs with a one-batch scanner queue."""

from itertools import cycle, islice


def generate(seed, ticks):
    # The fixture uses integer draws with a fixed sequence on every platform.
    stream = seed & 0xFFFFFFFFFFFFFFFF

    def draw(choices):
        nonlocal stream
        stream = (6364136223846793005 * stream + 1442695040888963407) & 0xFFFFFFFFFFFFFFFF
        return (stream * choices) >> 64

    pitch = (38, 50, 64, 76)[draw(4)]
    backfeed = 3 + draw(10)
    proof_dots = 4000 + draw(8001)
    jobs = []
    for _ in range(3 + draw(6)):
        cartons = 6 + draw(25)
        per_carton = (4, 6, 8, 12, 16, 24)[draw(6)]
        item_dots = 6500 + draw(12501)
        carton_dots = 18000 + draw(20001)
        jobs.append((cartons * per_carton, cartons, item_dots, carton_dots))

    # Meters include one small run before the first queued production job.
    done_cartons = 1 + draw(2)
    done_items = done_cartons * (4 + draw(4))
    ribbon = pitch * (done_items + done_cartons + 1)
    dots = done_items * jobs[0][2] + done_cartons * jobs[0][3] + proof_dots
    state = (done_items + jobs[0][0], done_cartons + jobs[0][1],
             done_items, done_cartons, ribbon, ribbon + 2 * backfeed, dots)

    schedule = []
    for printing, arriving in zip(jobs, jobs[1:] + jobs[:1]):
        units, boxes = arriving[:2]
        u, c = printing[2:]
        schedule.append((
            (1, 0, 0, 0, 0, 0, 0, units),
            (0, 1, 0, 0, 0, 0, 0, boxes),
            (1, 0, 0, 0, 0, 0, 0, 0),
            (0, 1, 0, 0, 0, 0, 0, 0),
            (pitch, pitch, -pitch, -pitch, 1, 0, 0, pitch),
            (pitch, pitch, -pitch, -pitch, 0, 1, 0, pitch + 2 * backfeed),
            (u, c, -u, -c, 0, 0, 1, proof_dots),
        ))
    return state, tuple(schedule), ticks


def direct(state, schedule, ticks):
    if not ticks:
        return state
    items, cartons, done_items, done_cartons, ribbon, travel, dots = state
    pitch = schedule[0][4][0]
    extra_travel = schedule[0][5][-1] - pitch
    proof_dots = schedule[0][6][-1]
    for step in islice(cycle(schedule), ticks):
        units = items - done_items
        boxes = cartons - done_cartons
        feed = (units + boxes + 1) * pitch
        ribbon += feed
        travel += feed + extra_travel
        dots += units * step[6][0] + boxes * step[6][1] + proof_dots
        done_items, done_cartons = items, cartons
        items += step[0][-1]
        cartons += step[1][-1]
    return items, cartons, done_items, done_cartons, ribbon, travel, dots
