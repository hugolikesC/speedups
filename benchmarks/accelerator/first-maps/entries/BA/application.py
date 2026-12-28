"""Waiting time for a connection on a repeating weekly timetable."""


def label():
    return "Minutes until the next feasible rail connection"


def unique(seed, n):
    transfers = (0, 5, 10, 15, 20, 30, 45, 60, 90, 120)
    services = ("1111111", "1111100", "0000011", "1010100",
                "0101000", "0000100", "0000001", "1111110")
    plan, origin = divmod(seed - 1, 10080)
    plan, shift = divmod(plan, 1440)
    route, change = divmod(plan, len(transfers))
    rows = []
    for i in range(n):
        # A stride coprime to the number of minutes in a week.
        minute = (420 + 811 * origin + 277 * i) % 10080
        day, arrival = divmod(minute, 1440)
        departure = (arrival + shift + (55 + 37 * i + 13 * day) % 185) % 1440
        minimum = transfers[(change + i + day) % len(transfers)]
        service = services[(route + i + arrival // 60) % len(services)]
        rows.append(f"{day + 1} {arrival // 60:02d}{arrival % 60:02d} "
                    f"{minimum} {departure // 60:02d}{departure % 60:02d} {service}")
    return tuple(rows)


def convert(item):
    day, arrival, minimum, departure, service = item.split()
    transfer = int(minimum)
    arrival_minute = int(arrival[:2]) * 60 + int(arrival[2:])
    departure_minute = int(departure[:2]) * 60 + int(departure[2:])
    ready = (int(day) - 1) * 1440 + arrival_minute + transfer
    # Each operating weekday has a next departure within one week of ready.
    extra = min((d * 1440 + departure_minute - ready) % 10080
                for d, active in enumerate(service) if active == "1")
    return transfer + extra


def fast(items):
    results = dict.fromkeys(items)
    for item in results:
        day, arrival, minimum, departure, service = item.split()
        a, b = int(arrival), int(departure)
        # HHMM counts 100 units per hour. Remove 40 for each full hour.
        gap = b - a - 40 * (b // 100 - a // 100)
        # First date whose departure time meets the transfer requirement.
        days = (int(minimum) - gap + 1439) // 1440
        first = (int(day) - 1 + days) % 7
        if service[first] == "0":
            days += (service + service).index("1", first) - first
        results[item] = days * 1440 + gap

    if len(results) == len(items):
        return tuple(results.values())
    if len(results) == 1:
        return (results[items[0]],) * len(items)
    return tuple(map(results.__getitem__, items))
