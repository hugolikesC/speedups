"""Dispatch alerts for manufacturing orders at a finishing shop."""

from random import Random


def compute(row):
    """Return alert band, work minutes, latest start and remaining slack."""
    left = row[6] - row[7]
    if left == 0:
        return (3, 0, 0, 0)

    mode = row[2]
    cycle = row[9]
    if mode == 0:  # Individual bench work
        run = left * cycle
    elif mode == 1:  # One cycle per rack, including a partial last rack
        capacity = row[10]
        run = ((left + capacity - 1) // capacity) * cycle
    else:  # Conveyor transit followed by spaced departures
        run = cycle + (left - 1) * row[11]

    minutes = (row[8] + run + 59) // 60
    latest = row[5] - minutes
    now, ready = row[3], row[4]
    slack = latest - (ready if ready > now else now)
    priority = row[1]
    if priority == 2 or slack <= 0:
        band = 0
    elif priority == 1 or slack < 30:
        band = 1
    else:
        band = 2
    return band, minutes, latest, slack


def special(rows, requests):
    """One pass over the snapshot tuples, without building a dispatch queue."""
    answers = []
    append = answers.append
    for (_, priority, mode, now, ready, due, units, done, setup,
         cycle, capacity, pitch) in rows:
        n = units - done
        if not n:
            append((3, 0, 0, 0))
            continue
        if mode == 2:
            seconds = setup + cycle + (n - 1) * pitch
        elif mode == 0:
            seconds = setup + n * cycle
        else:
            seconds = setup + (1 + (n - 1) // capacity) * cycle
        duration = (seconds + 59) // 60
        start = due - duration
        margin = start - (now if now >= ready else ready)
        band = 0 if margin <= 0 or priority == 2 else 1 if margin < 30 or priority else 2
        append((band, duration, start, margin))
    return tuple(answers)


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    def machine(mode):
        if mode == 0:
            return 12 + pick(50), 0, 0
        if mode == 1:
            return 180 + pick(421), 6 + pick(15), 0
        return 120 + pick(301), 0, 3 + pick(14)

    # Refresh the shift board every five minutes, including closed tickets.
    ordinary = []
    for ticket in range(24 + pick(8)):
        mode = pick(3)
        cycle, capacity, pitch = machine(mode)
        quantity = 20 + pick(101)
        setup = 60 + pick(421)
        ready = pick(36) - 10
        begin = ready + pick(16)
        due = ready + 30 + pick(91)
        priority = 1 if pick(4) == 0 else 0
        revision = 1 + pick(16)
        for refresh in range(10):
            now = refresh * 5
            elapsed = max(0, (now - begin) * 60)
            running = max(0, elapsed - setup)
            if mode == 2:
                done = 0 if running < cycle else 1 + (running - cycle) // pitch
            else:
                done = (running // cycle) * (capacity or 1)
            if refresh == revision and done < quantity:
                priority = (priority + 1 + pick(2)) % 3
            ordinary.append((ticket, priority, mode, now, ready, due, quantity,
                             min(quantity, done), max(0, setup - elapsed),
                             cycle, capacity, pitch))
    ordinary.sort(key=lambda row: row[3])

    # A capacity change forces a new route and priority for each queued lot.
    queued, revised = [], []
    for ticket in range(92 + pick(41)):
        mode = pick(3)
        priority = pick(2)
        ready = 20 + pick(51)
        due = ready + 20 + pick(121)
        quantity = 10 + pick(171)
        queued.append((ticket, priority, mode, 0, ready, due, quantity, 0,
                       60 + pick(541), *machine(mode)))
        alternate = (mode + 1 + pick(2)) % 3
        priority = (priority + 1 + pick(2)) % 3
        revised.append((ticket, priority, alternate, 15, ready, due, quantity, 0,
                        60 + pick(541), *machine(alternate)))

    return {"ordinary": (tuple(ordinary), ()), "adverse": (tuple(queued + revised), ())}
