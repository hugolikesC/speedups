"""Festival crews send planning requests during a site inspection.

Each area has six quotes in order for surfacing, leads, rope, cart routes,
signs and seating. The final vendor strip needs just surfacing and leads.
Three crews each inspect a main area and a backup. A supervisor confirms
one early quote after the other reports arrive. Later calls revisit busy
areas or repeat an unchanged quote for dispatch. A different area has its
own quote even when the crew asks the same question.

This is a synthetic model with no measured field distribution.
"""

from random import Random


def demand(seed, count):
    rng = Random(seed)
    crews = [(0, 1), (2, 3), (4, 5)]
    rng.shuffle(crews)
    areas = rng.sample(range(21), 6)
    jobs = []
    for i, tasks in enumerate(crews):
        main = 6 * areas[i]
        backup = 6 * areas[i + 3]
        reports = [main + tasks[0], main + tasks[1], backup + rng.choice(tasks)]
        rng.shuffle(reports)
        jobs.extend(reports)
    jobs.append(rng.choice(jobs[:3]))

    # Traffic concentration and the need for dispatch confirmations vary by day.
    busy = areas[:3]
    focus = rng.randint(2, 7)
    confirmations = rng.randint(1, 4)
    visits = crews + [(3, 4), (1, 2)]
    while len(jobs) < count:
        if rng.randrange(10) < confirmations:
            delay = rng.randint(3, min(len(jobs), 22))
            jobs.append(jobs[-delay])
            continue
        area = rng.choice(busy) if rng.randrange(10) < focus else rng.randrange(22)
        tasks = (0, 1) if area == 21 else rng.choice(visits)
        first = rng.randrange(2)
        jobs.append(6 * area + tasks[first])
        if rng.randrange(3) == 0:
            jobs.append(6 * area + tasks[1 - first])
    return tuple(jobs[:count])
