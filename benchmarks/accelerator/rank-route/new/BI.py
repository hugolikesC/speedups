from random import Random

TITLE = "Golf course obstacle maintenance shortlist"
DESCRIPTION = ("Grounds staff select up to twelve obstacles by repair priority, then by "
               "earliest service deadline. Ties retain the order of the inspection route.")


def make(n, seed):
    rng = Random(seed)
    # Each obstacle type has a routine service interval in days.
    schedule = (
        ("greenside bunker", 1),
        ("fairway bunker", 3),
        ("grass hollow", 7),
        ("ditch bank", 14),
        ("pond edge", 21),
    )
    rows = []
    hole_index = 0
    while len(rows) < n:
        course, hole = divmod(hole_index, 18)
        count = min(rng.randint(1, 5), n - len(rows))
        for slot in range(1, count + 1):
            location = f"C{course + 1:03d}-H{hole + 1:02d}-{slot}"
            obstacle, interval = rng.choice(schedule)
            # 1 is damaged, 2 is worn, 3 needs routine upkeep.
            priority = rng.choice((1, 2, 2, 2, 3, 3, 3, 3))
            days_since_service = rng.randint(0, 2 * interval)
            rows.append((location, obstacle, priority, interval, days_since_service))
        hole_index += 1
    return tuple(rows)


def primary(row):
    return row[2]


def secondary(row):
    return row[3] - row[4]


def limit(n):
    return min(n, 12)
