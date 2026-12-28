"""Dispatch departures and delivery promises for a synthetic parcel network."""

from random import Random


# Shifts in minutes relative to each service's published departure.
_DEPOTS = (-30, 0, 15, 45)
_WEEKDAYS = (0, 0, 0, 0, 0, 2, 1)
_MWF = (0, 1, 0, 1, 0, 2, 1)

# Scheduled minute, delivery deadline minute, days to next departure,
# then transit days for local, nearby, regional and distant routes.
_SERVICES = (
    (840, 1200, _MWF, (3, 4, 5, 7)),
    (960, 1080, _WEEKDAYS, (1, 2, 3, 4)),
    (1080, 720, _WEEKDAYS, (1, 1, 2, 2)),
    (1140, 540, _WEEKDAYS, (1, 1, 1, 1)),
)


def compute(row):
    day, minute, tier = row[0], row[1], row[3]
    if tier == 4:
        # The local courier has its own daily schedule.
        if minute > 1080:
            day += 1
            trip = 480
        else:
            trip = max(480, (minute + 29) // 30 * 30)
        return day, trip, day, trip + 120

    base, deadline, wait, transit = _SERVICES[tier]
    trip = base + _DEPOTS[row[2]]
    if row[6] > 15000:
        minute += 30
    if minute > trip:
        day += 1
    day += wait[day % 7]

    days = transit[row[4]]
    week = 6 if tier >= 2 and row[5] else 5
    # Departure is always a weekday. Skip the closed days of each crossed week.
    due = day + days + (7 - week) * ((day % 7 + days) // week)
    return day, trip, due, deadline


def special(rows, requests):
    """Process a manifest in one pass with local schedule lookups."""
    services, shifts = _SERVICES, _DEPOTS
    out = []
    for day, minute, depot, tier, zone, saturday, grams in rows:
        if tier == 4:
            if minute <= 480:
                trip = 480
            elif minute > 1080:
                day += 1
                trip = 480
            else:
                trip = (minute + 29) // 30 * 30
            out.append((day, trip, day, trip + 120))
            continue

        base, deadline, wait, transit = services[tier]
        trip = base + shifts[depot]
        if minute > trip - (30 if grams > 15000 else 0):
            day += 1
        day += wait[day % 7]
        days = transit[zone]
        span = day % 7 + days
        if tier >= 2 and saturday:
            due = day + days + span // 6
        else:
            due = day + days + 2 * (span // 5)
        out.append((day, trip, due, deadline))
    return tuple(out)


def cases(seed):
    rand = Random(seed).random

    def pick(limit):
        return int(rand() * limit)

    def parcel(day, minute, depot, tier):
        zone = 0 if tier == 4 else pick(4)
        saturday = pick(2)
        if tier == 4:
            grams = 1 + pick(5000)
        elif pick(8) == 0:
            grams = 15001 + pick(15000)
        else:
            grams = 1 + pick(15000)
        return day, minute, depot, tier, zone, saturday, grams

    # A pickup closes one manifest. Parcels on it share the release time
    # and depot, but mix route bands, receiver schedules and service tiers.
    mixed = []
    start = 7 * pick(52)
    tiers = (0, 0, 0, 1, 1, 1, 1, 2, 2, 3, 4)
    for day in range(start, start + 14):
        for window in (630, 930):
            depot = pick(4)
            minute = window + pick(240)
            for _ in range(16):
                mixed.append(parcel(day, minute, depot, tiers[pick(len(tiers))]))

    # A support queue combines unrelated bookings from the past eight weeks.
    singles = tuple(parcel(pick(56), pick(1440), pick(4), pick(5)) for _ in range(448))
    return {"ordinary": (tuple(mixed), ()), "adverse": (singles, ())}
