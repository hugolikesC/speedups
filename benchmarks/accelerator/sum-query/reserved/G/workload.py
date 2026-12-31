"""Area-weighted lighting exposure over surveyed museum wall sections."""

SOURCE = "sum((wall[1] * wall[2] - wall[3]) * (room[1] * day[1] + room[2] * day[2] + room[3] * day[3]) for room in rooms for wall in sections if wall[0] == room[0] for day in days if day[0] == wall[0])"


def direct(data):
    rooms = data["rooms"]
    sections = data["sections"]
    days = data["days"]
    return sum((wall[1] * wall[2] - wall[3]) * (room[1] * day[1] + room[2] * day[2] + room[3] * day[3]) for room in rooms for wall in sections if wall[0] == room[0] for day in days if day[0] == wall[0])


def generate(seed, n):
    # A fixed integer recurrence keeps sampling and shuffling reproducible.
    state = seed % 2147483646 + 1

    def draw(limit):
        nonlocal state
        state = state * 48271 % 2147483647
        return state * limit // 2147483647

    def shuffle(rows):
        for i in range(len(rows) - 1, 0, -1):
            j = draw(i + 1)
            rows[i], rows[j] = rows[j], rows[i]

    rooms = []
    for i in range(n):
        display = (50, 75, 100, 150, 200)[draw(5)]
        rooms.append((100 + 11*i, display, 200 + 25*draw(9), draw(11)))
    shuffle(rooms)

    # The survey covers part of the room catalogue. Schedule at least
    # two sections and days per surveyed room when the sample permits.
    surveyed = 1 + n // 4
    sections, days = [], []
    for i in range(n):
        if i < 2 * surveyed:
            section_room = day_room = rooms[i % surveyed][0]
        else:
            section_room = rooms[draw(surveyed)][0]
            day_room = rooms[draw(surveyed if draw(4) else n)][0]
        width, height = 12 + draw(73), 18 + draw(23)
        excluded = draw(width * height // 3 + 1)
        sections.append((section_room, width, height, excluded))

        public = (0, 300, 360, 420, 480, 540, 600)[draw(7)]
        setup = 15 * draw(9)
        days.append((day_room, public, setup, 1440 - public - setup))

    shuffle(rooms)
    shuffle(sections)
    shuffle(days)
    return {"rooms": tuple(rooms), "sections": tuple(sections), "days": tuple(days)}
