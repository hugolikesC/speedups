"""Scheduled interchange time on coordinated island connections."""

from random import Random


SOURCE = (
    "sum((ferry[1] - coach[2] - coach[3]) + (launch[0] - ferry[3] - 10) "
    "+ (bus[2] - launch[2] - bus[3]) "
    "for coach in coaches for ferry in crossings if ferry[0] == coach[1] "
    "for launch in launches if ferry[2] == launch[1] "
    "for bus in shuttles if bus[1] == launch[3])"
)


def direct(data):
    coaches = data["coaches"]
    crossings = data["crossings"]
    launches = data["launches"]
    shuttles = data["shuttles"]
    return sum(
        (ferry[1] - coach[2] - coach[3]) + (launch[0] - ferry[3] - 10)
        + (bus[2] - launch[2] - bus[3])
        for coach in coaches
        for ferry in crossings if ferry[0] == coach[1]
        for launch in launches if ferry[2] == launch[1]
        for bus in shuttles if bus[1] == launch[3]
    )


def _crossing(rng, service, wave, minute):
    arrival = minute - rng.choice((0, 5, 5, 10, 15))
    departure = arrival - rng.choice((45, 55, 70, 90))
    return service, departure, wave, arrival


def _launch(rng, service, wave, minute):
    departure = minute + rng.choice((10, 10, 15, 20, 25))
    arrival = departure + rng.choice((20, 30, 35, 50, 65))
    return departure, wave, arrival, service


def _coach(rng, run, crossings):
    # Serve every departure once, then add other feeder routes.
    trip = run if run < len(crossings) else rng.randrange(len(crossings))
    walk = rng.randint(3, 12)
    arrival = crossings[trip][1] - walk - rng.choice((5, 10, 15, 20, 30))
    return run, trip, arrival, walk


def _shuttle(rng, run, launches):
    trip = run if run < len(launches) else rng.randrange(len(launches))
    walk = rng.randint(2, 9)
    departure = launches[trip][2] + walk + rng.choice((0, 5, 5, 10, 15))
    return run, trip, departure, walk


def generate(seed, n):
    """Build advertised connections. Clock readings are minutes after midnight."""
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("Expected 1 to 8192 feeder runs")
    rng = Random(seed)
    # Wave numbers include the service date even when clock readings repeat.
    slots = (510, 675, 855, 1050)
    waves = (n + 11) // 12
    minutes = tuple(slots[i % 4] + rng.choice((-5, 0, 5)) for i in range(waves))
    crossings = tuple(_crossing(rng, i, i % waves, minutes[i % waves])
                      for i in range((n + 3) // 4))
    launches = tuple(_launch(rng, i, i % waves, minutes[i % waves])
                     for i in range((n + 2) // 3))
    coaches = tuple(_coach(rng, i, crossings) for i in range(n))
    shuttles = tuple(_shuttle(rng, i, launches) for i in range((n + 1) // 2))
    return {"coaches": coaches, "crossings": crossings,
            "launches": launches, "shuttles": shuttles}
