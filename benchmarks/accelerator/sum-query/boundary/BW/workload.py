"""Idle seat-minutes across alternative station lounge assignments."""

SOURCE = "sum((bay[0] - party[1] - 1) * (train[1] - train[2]) for party in requests for train in departures if train[0] == party[0] for bay in bays if bay[0] > party[1])"


def direct(data):
    requests = data["requests"]
    departures = data["departures"]
    bays = data["bays"]
    return sum(
        (bay[0] - party[1] - 1) * (train[1] - train[2])
        for party in requests
        for train in departures if train[0] == party[0]
        for bay in bays if bay[0] > party[1]
    )


def generate(seed, n):
    state = seed % 2147483646 + 1

    def draw(limit):
        nonlocal state
        state = 16807 * state % 2147483647
        return state * limit // 2147483647

    corridors = (n + 5) // 6
    sizes = (1, 1, 1, 2, 2, 2, 3, 3, 4, 5, 6)
    capacities = (2, 2, 3, 4, 4, 4, 6, 8)
    requests = []
    departures = []
    bays = []
    for i in range(n):
        # Sample a solo and a pair per corridor with two departure options.
        # Additional demand and departures favour the busier corridors.
        if i < 2 * corridors:
            route = line = i % corridors
            people = 1 + i // corridors
        else:
            route = min(draw(corridors), draw(corridors), draw(corridors))
            line = min(draw(corridors), draw(corridors))
            people = sizes[draw(len(sizes))]
        requests.append((100 + route, people, 1 + draw(8), 1 + i))

        platform = 1 + draw(16)
        walk = 2 + (platform + 1) // 2
        boarding = 15 + 5 * draw(40)
        departures.append((100 + line, boarding, walk, platform))

        capacity = (4, 2, 6)[i] if i < 3 else capacities[draw(len(capacities))]
        bays.append((capacity, 1 + i // 40, 1 + (i // 5) % 8, 1 + i % 5))

    return {"requests": tuple(requests), "departures": tuple(departures), "bays": tuple(bays)}
