"""Count unbooked room-nights at a hotel over consecutive reservation days.

Opening occupancy is the number of rooms in use before the first morning.
Departures release rooms before that day's arrivals. Each room still free
after check-in contributes one room-night to the total for that evening.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    rooms = rng.randint(36, 180)
    opening = rng.randint(rooms // 3, rooms)
    occupied = opening
    first_weekday = rng.randrange(7)
    arrivals = []
    departures = []
    for day in range(n):
        weekday = (first_weekday + day) % 7
        # More guests leave on Sunday. Weekend demand peaks on Friday
        # and Saturday, but only confirmed bookings enter the daily log.
        if weekday == 6:
            leaving = rng.randint(occupied // 2, 3 * occupied // 4)
        else:
            leaving = rng.randint(occupied // 5, occupied // 2)
        if weekday in (4, 5):
            requests = rng.randint(rooms // 3, rooms // 2)
        else:
            requests = rng.randint(rooms // 8, rooms // 3)
        occupied -= leaving
        arriving = min(requests, rooms - occupied)
        occupied += arriving
        arrivals.append(arriving)
        departures.append(leaving)
    return rooms, opening, arrivals, departures


def total(rooms, opening, arrivals, departures):
    free = rooms - opening
    room_nights = 0
    for arriving, leaving in zip(arrivals, departures):
        free += leaving - arriving
        room_nights += free
    return room_nights


def check(rooms, opening, arrivals, departures):
    # Each change affects the current night and every night still to come.
    nights = len(arrivals)
    released = sum((nights - day) * count for day, count in enumerate(departures))
    taken = sum((nights - day) * count for day, count in enumerate(arrivals))
    return (rooms - opening) * nights + released - taken
