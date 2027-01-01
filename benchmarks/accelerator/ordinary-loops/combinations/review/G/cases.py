"""Test fixed seat reservations, successive assignments and final index reads."""


def available(n, rooms, rows, seats):
    count = 0
    held = rooms * seats
    for day in range(n):
        count += rooms * rows * seats - held
        rooms += 1
        rows += 2
        seats += 1
    return count


def with_last_day(n, rooms, rows, seats):
    count = 0
    held = rooms * seats
    for day in range(n):
        count += rooms * rows * seats - held
        rooms += 1
        rows += 2
        seats += 1
    return count + day


def starting_day(n, rooms, rows, seats, day):
    count = 0
    held = rooms * seats
    for day in range(n):
        count += rooms * rows * seats - held
        rooms += 1
        rows += 2
        seats += 1
    return count + day


def staged(n, rooms, rows, seats):
    count = 0
    held = rooms * seats
    for day in range(n):
        capacity = rooms * seats
        capacity = capacity * rows
        capacity = capacity - held
        count += capacity
        rooms += 1
        rows += 2
        seats += 1
    return count


def carry_in(n, opening, rows, seats, count):
    rooms = opening
    for day in range(n):
        count += rooms * rows * seats
        rooms += 1
        rows += 2
        seats += 1
    return count


def from_layout(n, rooms, rows, seats):
    held = rooms * seats
    count = held
    for day in range(n):
        count += rooms * rows * seats - held
        rooms += 1
        rows += 2
        seats += 1
    return count


def revised(n, rooms, rows, seats, added):
    count = 0
    for day in range(n):
        count += rooms * rows * seats
        rooms += added
        rooms -= 1
        rows += 2
        seats += 1
    return count


def cases():
    layout = (607, 3, 5, 9)
    empty = (0, 3, 5, 9)
    return (
        (available, layout, {}),
        (available, empty, {}),
        (available, (1, 7, 1, 4), {}),
        (available, (450, 0, 5, 7), {}),
        (with_last_day, layout, {}),
        (with_last_day, empty, {}),
        (with_last_day, (1, 7, 1, 4), {}),
        (starting_day, layout, {"day": -8}),
        (starting_day, empty, {"day": -8}),
        (staged, layout, {}),
        (staged, (511, 12, 1, 2), {}),
        (carry_in, layout, {"count": 37}),
        (carry_in, empty, {"count": None}),
        (carry_in, layout, {"count": None}),
        (carry_in, layout, {"count": 0.5}),
        (from_layout, layout, {}),
        (from_layout, empty, {}),
        (from_layout, (0, None, 7, 2), {}),
        (revised, layout, {"added": 1}),
        (revised, layout, {"added": 3}),
        (revised, (1, 2, 3, 4), {"added": None}),
    )
