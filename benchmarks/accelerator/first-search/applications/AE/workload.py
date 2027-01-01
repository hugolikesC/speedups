"""Search fixed-length departure sheets for direct coach routes.

Each fictional terminal has eight bays. Every bay dispatches a coach in
the opening wave, then two busy routes run more often. A travel planner
looks up a mix of scheduled routes and plausible origin-destination pairs
with no direct service. Both use the same directional naming convention.
"""

from random import Random


TERMINALS = (
    "Alderquay", "Briarhaven", "Cliffmere", "Dunegate", "Emberwick", "Fernport",
    "Glassfen", "Hearthbank", "Ivymarch", "Juniperholt", "Kitewater", "Larkmill",
    "Mossreach", "Nettleford", "Opalwharf", "Pinehollow", "Quartzbay", "Reedspire",
    "Slatebridge", "Thornvale", "Umberfield", "Vinecrest", "Wrenbrook", "Yewhaven",
)


def generate(seed, count, length, terms):
    rng = Random(seed)
    origins = rng.sample(TERMINALS, min(count, len(TERMINALS)))
    departures = {}
    running = []
    proposed = []
    for origin in origins:
        names = [f"{origin} to {stop}" for stop in TERMINALS if stop != origin]
        rng.shuffle(names)
        departures[origin] = names[:8]
        running.extend(names[:8])
        proposed.extend(names[8:])

    files = []
    for index in range(count):
        day, station = divmod(index, len(origins))
        origin = origins[station]
        routes = departures[origin]
        heading = f"{origin} departures | Day {day + 1:02d}\nTime   Bay  Route\n"
        sheet = bytearray(heading, "ascii")
        opening = list(range(8))
        rng.shuffle(opening)
        minute = 300 + rng.randrange(12)
        for trip in range(length // 16 + 1):
            if trip < 8:
                bay = opening[trip]
            else:
                bay = rng.choice((0, 0, 0, 1, 1, 2, 3, 4, 5, 6, 7))
            hour, part = divmod(minute, 60)
            line = f"{hour:02d}:{part:02d}   {bay + 1}   {routes[bay]}\n".encode("ascii")
            if len(sheet) + len(line) > length:
                break
            sheet.extend(line)
            minute += rng.randint(2, 5)
        # Space padding keeps the final route intact.
        files.append(bytes(sheet[:length]).ljust(length))

    scheduled = min(len(running), terms * 5 // 8)
    if terms - scheduled > len(proposed):
        # A short set of sheets can also be searched for services from
        # terminals outside that set.
        proposed.extend(
            f"{origin} to {stop}"
            for origin in TERMINALS if origin not in departures
            for stop in TERMINALS if stop != origin
        )
    requests = rng.sample(running, scheduled)
    requests.extend(rng.sample(proposed, terms - scheduled))
    rng.shuffle(requests)
    return tuple(files), tuple(route.encode("ascii") for route in requests)
