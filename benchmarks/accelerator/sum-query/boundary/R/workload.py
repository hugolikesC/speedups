"""Savings from reusable place mats over a dining room's service calendar."""

SOURCE = "sum(room[1] * (room[2] * (room[3] - mat[2] - mat[3]) - mat[1]) for room in rooms for mat in mats if mat[0] < room[0])"


def direct(data):
    rooms = data["rooms"]
    mats = data["mats"]
    return sum(
        room[1] * (room[2] * (room[3] - mat[2] - mat[3]) - mat[1])
        for room in rooms
        for mat in mats
        if mat[0] < room[0]
    )


def generate(seed, n):
    """Sample dining plans and supplier quotes in millimetres and cents."""
    state = 1 + seed % 2147483646

    def pick(limit):
        nonlocal state
        state = (state * 48271) % 2147483647
        return state * limit // 2147483647

    spaces = (400, 400, 425, 425, 425, 450, 450, 450, 475, 500, 525)
    seats = (12, 16, 24, 32, 40, 48, 60, 72, 96, 120, 160)
    services = (20, 40, 60, 90, 120, 180, 240, 300)
    standards = (400, 425, 425, 450, 450, 450, 475)
    rooms, mats = [], []
    for i in range(n):
        space = spaces[pick(len(spaces))]
        count = seats[pick(len(seats))]
        sittings = services[pick(len(services))]
        disposable = 14 + pick(23)
        rooms.append((space, count, sittings, disposable))

        # Each supplier offers six standard designs, a compact and an oversize.
        position = i % 8
        if position == 1:
            width = 350 + 25 * pick(2)
        elif position == 7:
            width = 500 + 25 * pick(2)
        else:
            width = standards[pick(len(standards))]
        price = 2 * width - 400 + pick(241)
        washing = 7 + (width - 350) // 50 + pick(10)
        collection = 1 + pick(5)
        mats.append((width, price, washing, collection))
    return {"rooms": tuple(rooms), "mats": tuple(mats)}
