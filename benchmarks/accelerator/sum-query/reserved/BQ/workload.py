"""Audit transport margins by recombining kayak shuttle quotes."""


SOURCE = "sum(trip[3] - rack[2] - trailer[2] - van[1] - van[2] - crew[2] - trip[0] * (rack[3] + crew[3]) - (trip[1] + crew[1]) * (trailer[3] + van[3]) for trip in trips for rack in racks if rack[0] >= trip[0] for trailer in trailers if trailer[0] == rack[1] for van in vans if van[0] == trailer[1] for crew in crews if crew[0] == trip[2])"


def direct(data):
    trips = data["trips"]
    racks = data["racks"]
    trailers = data["trailers"]
    vans = data["vans"]
    crews = data["crews"]
    return sum(trip[3] - rack[2] - trailer[2] - van[1] - van[2] - crew[2] - trip[0] * (rack[3] + crew[3]) - (trip[1] + crew[1]) * (trailer[3] + van[3]) for trip in trips for rack in racks if rack[0] >= trip[0] for trailer in trailers if trailer[0] == rack[1] for van in vans if van[0] == trailer[1] for crew in crews if crew[0] == trip[2])


def generate(seed, n):
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("expected 1 to 8192 quotes")
    stream = seed & 0xffffffff

    def draw(limit):
        nonlocal stream
        stream = (1664525 * stream + 1013904223) & 0xffffffff
        return (stream * limit) >> 32

    def shuffled(rows):
        for pos in range(len(rows) - 1, 0, -1):
            other = draw(pos + 1)
            rows[other], rows[pos] = rows[pos], rows[other]
        return tuple(rows)

    trips, racks, trailers, vans, crews = [], [], [], [], []
    # Start with complete quotes. Each table then becomes a separate
    # catalogue of offers, including repeated formats and landing sites.
    for _ in range(n):
        slots = (2, 4, 4, 4, 6, 6, 8, 8, 10, 12)[draw(10)]
        boats = slots - draw(min(slots, 3))
        rail = (1, 1, 1, 2, 2, 3, 4)[draw(7)]
        hitch = (1, 1, 1, 2, 2, 3)[draw(6)]
        landing = (1, 1, 1, 2, 2, 3, 4, 5, 6, 7, 8)[draw(11)]
        km = 10 + 12 * landing + draw(72)
        price = 10500 + boats * (1800 + draw(1200)) + km * (35 + draw(40)) + draw(6500)
        trips.append((boats, km, landing, price))
        racks.append((slots, rail, 500 + 90 * slots + draw(600), 30 + draw(75)))
        trailers.append((rail, hitch, 1400 + draw(2600), 5 + draw(12)))
        vans.append((hitch, 3200 + draw(3600), 4000 + draw(5600), 20 + draw(30)))
        crews.append((landing, draw(31), 1100 + draw(2500), 150 + draw(420)))

    return {"trips": shuffled(trips), "racks": shuffled(racks),
            "trailers": shuffled(trailers), "vans": shuffled(vans),
            "crews": shuffled(crews)}
