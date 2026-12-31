"""Budget comparisons for location-flexible, one-day conference inquiries."""

from random import Random


def _inquiry(rng, number):
    people = rng.choice((20, 30, 40, 60, 80, 100, 120, 160, 200, 250))
    hours = rng.choice((4, 6, 6, 8, 8, 9))
    budget = 600 + 100 * hours + people * rng.choice((40, 50, 60, 75, 90))
    return number, people, hours, budget


def _inventory(rng, room_count):
    rooms, menus, equipment = [], [], []
    hotel = 0
    while len(rooms) < room_count:
        tier = rng.choice((0, 1, 1, 2, 2, 3))
        # Each hotel offers one to four menus to every conference room.
        for menu in range(rng.randrange(1, 5)):
            meal = 22 + 5 * tier + 8 * menu + rng.randrange(6)
            service = 25 + 4 * tier + 5 * menu
            setup = 90 + 30 * tier + 25 * menu
            menus.append((hotel, meal, service, setup))

        available = min(room_count - len(rooms), rng.randrange(1, 5))
        for _ in range(available):
            room = len(rooms)
            seats = rng.choice((30, 40, 60, 80, 100, 120, 150, 180, 240, 320))
            hire = 300 + 175 * tier + seats * rng.randrange(5, 10)
            rooms.append((seats, hotel, room, hire))
            # Basic self-service gear is always available. Larger rooms
            # can require a second technician for a broadcast package.
            for package in range(rng.randrange(1, 4)):
                gear = 95 + 45 * tier + 225 * package + seats // 2
                crew = 0 if package == 0 else 1 + int(package == 2 and seats >= 150)
                wage = 40 + 5 * tier + 10 * package
                equipment.append((room, gear, crew, wage))
        hotel += 1
    return tuple(rooms), tuple(menus), tuple(equipment)


def _balance():
    people, hours, budget = (("col", 0, k) for k in (1, 2, 3))
    hire = ("col", 1, 3)
    meal, service, setup = (("col", 2, k) for k in (1, 2, 3))
    gear, crew, wage = (("col", 3, k) for k in (1, 2, 3))
    fixed = ("+", hire, ("+", setup, gear))
    staffing = ("*", hours, ("+", service, ("*", crew, wage)))
    return "-", budget, ("+", fixed, ("+", ("*", people, meal), staffing))


def generate(seed, n):
    """Return inquiry, room, menu and equipment records for one event date."""
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("Expected between 1 and 8192 inquiries")
    rng = Random(seed)
    inquiries = tuple(_inquiry(rng, i) for i in range(n))
    tables = (inquiries, *_inventory(rng, (n + 3) // 4))
    edges = ((0, 1, "<=", 0), (1, 1, "==", 0), (1, 2, "==", 0))
    return tables, edges, 0, _balance()
