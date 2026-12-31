"""Planned learner contact time across community classes and venue timetables."""

SOURCE = "sum((booking[2] - booking[3]) * (block[2] - block[3]) * (slot[2] - slot[1] - slot[3]) for booking in bookings for block in blocks if block[0] == booking[1] for slot in slots if block[1] == slot[0])"


def direct(data):
    bookings = data["bookings"]
    blocks = data["blocks"]
    slots = data["slots"]
    return sum((booking[2] - booking[3]) * (block[2] - block[3]) *
               (slot[2] - slot[1] - slot[3])
               for booking in bookings
               for block in blocks if block[0] == booking[1]
               for slot in slots if block[1] == slot[0])


def generate(seed, n):
    if not 1 <= n <= 8192:
        raise ValueError("n outside the supported range")
    # A fixed integer recurrence avoids version-specific sampling behaviour.
    state = seed & ((1 << 64) - 1)

    def draw(width):
        nonlocal state
        state = (6364136223846793005 * state + 1442695040888963407) % (1 << 64)
        return (state * width) >> 64

    classes = (n + 7) // 8
    bookings = []
    # The first two rounds are confirmed bookings. Later parties can withdraw.
    for ticket in range(n):
        course = ticket % classes if ticket < 2 * classes else draw(classes)
        places = (1, 1, 1, 2, 2, 3, 4)[draw(7)]
        withdrawn = 0
        if ticket >= 2 * classes and draw(5) == 0:
            withdrawn = 1 + draw(places)
        bookings.append((ticket + 1, 100 + course, places, withdrawn))

    blocks = []
    slots = []
    for course in range(classes):
        # Consecutive teaching blocks rotate through weekly timetable patterns.
        for term in range(min(n, 2 + draw(2))):
            pattern = 5000 + (course + term) % classes
            weeks = 8 + draw(5)
            closures = draw(3)
            blocks.append((100 + course, pattern, weeks, closures))

        # Each pattern has one meeting per selected day, with a longer break
        # for a longer session. Times are minutes from Monday at midnight.
        first_day = draw(2)
        start_hour = 9 + draw(10)
        for meeting in range(min(n, 2 + draw(2))):
            day = first_day + 2 * meeting
            start = 1440 * day + 60 * start_hour + 15 * draw(3)
            duration = (60, 75, 90, 120)[draw(4)]
            pause = 15 if duration == 120 else 5 * draw(3)
            slots.append((5000 + course, start, start + duration, pause))

    return {"bookings": tuple(bookings), "blocks": tuple(blocks), "slots": tuple(slots)}
