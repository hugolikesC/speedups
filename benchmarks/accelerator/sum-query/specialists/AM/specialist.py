"""Sum promised learner-minutes for the fixed community timetable query."""


def solve(data):
    bookings = data["bookings"]
    blocks = data["blocks"]
    slots = data["slots"]
    if not blocks or not bookings or not slots:
        return 0

    if len(blocks) == 1:
        # One requested key on each side needs no index.
        course, pattern, weeks, closed = blocks[0]
        weight = weeks - closed
        if not weight:
            return 0
        learners = 0
        for _, key, places, withdrawn in bookings:
            if key == course:
                learners += places - withdrawn
        if not learners:
            return 0
        minutes = 0
        for key, start, finish, pause in slots:
            if key == pattern:
                minutes += finish - start - pause
        return learners * weight * minutes

    people = {}
    enrolled = people.get
    for _, course, places, withdrawn in bookings:
        people[course] = enrolled(course, 0) + (places - withdrawn)

    weekly = {}
    duration = weekly.get
    for pattern, start, finish, pause in slots:
        weekly[pattern] = duration(pattern, 0) + (finish - start - pause)

    total = 0
    for course, pattern, weeks, closed in blocks:
        total += enrolled(course, 0) * (weeks - closed) * duration(pattern, 0)
    return total
