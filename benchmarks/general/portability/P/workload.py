"""Find the first reservation for each stop on a room-opening checklist."""

from random import Random


def project(row):
    """Pack the local day, building and three-digit room into one integer."""
    return (row[0] // 1440) * 10000 + row[1] * 1000 + row[2]


def special(rows, requests):
    """Make the first-occurrence index afresh for this calendar export."""
    if not requests:
        return ()
    first = {}
    insert = first.setdefault
    for i, row in enumerate(rows):
        insert((row[0] // 1440) * 10000 + row[1] * 1000 + row[2], i)
    get = first.get
    return tuple(get(code, -1) for code in requests)


def cases(seed):
    rng = Random(seed)

    def pick(n):
        return int(rng.random() * n)

    rows, requests = [], []
    for day in range(7):
        fair = day >= 5
        duty = None if fair else 1 + pick(3)
        bookings, route = [], []
        for building in range(1, 4):
            standby = pick(8)
            for position in range(8):
                floor, door = divmod(position, 4)
                room = 100 * (floor + 1) + door + 1
                if duty is None or building == duty:
                    # The route comes from the floor plan, including standby rooms.
                    route.append(day * 10000 + building * 1000 + room)
                if position == standby:
                    continue

                seats = (8, 12, 16, 24)[door]
                if fair:
                    slots = list(range(480, 1020, 45))
                    count = 8 + pick(5)
                else:
                    slots = [480, 600, 780, 900]
                    count = 3 + pick(2)
                while len(slots) > count:
                    slots.pop(pick(len(slots)))

                for slot in slots:
                    if fair:
                        start = slot + 5 * pick(2)
                        duration = 25 + 5 * pick(3)
                    else:
                        start = slot + 15 * pick(2)
                        duration = 45 + 15 * pick(4)
                    people = 2 + pick(seats - 1)
                    layout = pick(3)
                    bookings.append((day * 1440 + start, building, room,
                                     duration, people, layout))

        rows.extend(sorted(bookings))
        requests.extend(route)
        requests.append(route[pick(len(route))])  # Reopen one checklist entry.
        if day == 4:
            weekdays = tuple(rows), tuple(requests)

    return {"ordinary": weekdays, "adverse": (tuple(rows), tuple(requests))}
