"""First-year budget balances for office lighting upgrades."""

SOURCE = "sum(1000 * (room[3] - bid[1]) - room[0] * (1000 * (panel[2] + bid[2] * bid[3]) + 23 * panel[1] * room[2]) for room in rooms for panel in panels if panel[0] > room[1] for bid in bids if bid[0] == panel[3])"


def direct(data):
    rooms = data["rooms"]
    panels = data["panels"]
    bids = data["bids"]
    return sum(
        1000 * (room[3] - bid[1])
        - room[0] * (1000 * (panel[2] + bid[2] * bid[3]) + 23 * panel[1] * room[2])
        for room in rooms
        for panel in panels if panel[0] > room[1]
        for bid in bids if bid[0] == panel[3]
    )


def generate(seed, n):
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("Expected 1 to 8192 rooms")
    state = seed % 2147483646 + 1

    def draw(bound):
        # Integer sampling with a fixed recurrence across Python versions.
        nonlocal state
        state = (16807 * state) % 2147483647
        return state * bound // 2147483647

    rooms = []
    for i in range(n):
        # Five room types, from small side offices to open work areas.
        kind = i % 5
        fixtures = 4 + 2 * (kind + draw(5))
        existing = 1800 + 600 * kind
        hours = (225 + draw(41)) * (8 + draw(5))
        budget = 8500 + fixtures * (9500 + 500 * draw(15))
        rooms.append((fixtures, existing, hours, budget))

    panels = []
    for i in range((n + 1) // 2):
        mount = i % 3
        output = 4 + draw(5)
        watts = 4 * output + draw(5)
        price = 2200 + 650 * output + 1200 * mount + 100 * draw(20)
        panels.append((600 * output, watts, price, mount))

    bids = []
    for i in range((n + 2) // 3):
        mount = i % 3
        visit = 5000 + 500 * draw(15)
        minutes = 15 + 10 * mount + 5 * draw(4)
        cents_per_minute = 80 + 5 * draw(16)
        bids.append((mount, visit, minutes, cents_per_minute))
    return {"rooms": tuple(rooms), "panels": tuple(panels), "bids": tuple(bids)}
