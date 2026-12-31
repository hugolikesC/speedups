"""Budget margins across compatible campsite and equipment choices."""

from random import Random


SOURCE = "sum(trip[3] - (pitch[3] + tent[1] * tent[2] + tent[3] + kit[3] + trip[1] * kit[1] + trip[0] * (pitch[0] + trip[1] * pitch[1] + trip[2] * pitch[2] + tent[0] + trip[1] * kit[0] + kit[2])) for trip in itineraries for pitch in campsites for tent in rentals for kit in packages)"


def direct(data):
    itineraries = data["itineraries"]
    campsites = data["campsites"]
    rentals = data["rentals"]
    packages = data["packages"]
    return sum(
        trip[3] - (
            pitch[3] + tent[1] * tent[2] + tent[3] + kit[3] + trip[1] * kit[1]
            + trip[0] * (
                pitch[0] + trip[1] * pitch[1] + trip[2] * pitch[2]
                + tent[0] + trip[1] * kit[0] + kit[2]
            )
        )
        for trip in itineraries
        for pitch in campsites
        for tent in rentals
        for kit in packages
    )


def _trip(rng):
    nights = rng.choice((2, 2, 3, 3, 4, 5, 7))
    campers = rng.choice((1, 2, 2, 3, 4))
    cars = rng.choice((1, 1, 2)) if campers >= 3 else 1
    nightly_budget = rng.randrange(3500, 6001, 500) + campers * rng.randrange(700, 1501, 100)
    budget = nights * nightly_budget + rng.randrange(2500, 7501, 500)
    return nights, campers, cars, budget


def _pitch(rng):
    # Nightly pitch, camper and parking fees, then one booking charge.
    return (rng.randrange(1800, 3501, 100), rng.randrange(200, 601, 50),
            rng.choice((0, 0, 250, 400, 500)), rng.choice((0, 500, 800, 1000)))


def _tent(rng):
    # All tents sleep four. More elaborate tents take longer to put up.
    grade = rng.randrange(4)
    nightly = 1400 + grade * 600 + rng.randrange(0, 401, 100)
    minutes = 10 + grade * 6 + rng.randrange(10)
    return nightly, minutes, rng.randint(35, 65), 500 + grade * 400


def _kit(rng):
    # Bedding per person-night, laundry per person, stove per night, delivery.
    return (rng.randrange(200, 701, 50), rng.randrange(200, 501, 50),
            rng.randrange(200, 801, 100), rng.choice((0, 500, 900, 1200)))


def generate(seed, n):
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("expected 1 through 8192 trip plans")
    rng = Random(seed)
    return {
        "itineraries": tuple(_trip(rng) for _ in range(n)),
        "campsites": tuple(_pitch(rng) for _ in range((n + 1) // 2)),
        "rentals": tuple(_tent(rng) for _ in range((n + 2) // 3)),
        "packages": tuple(_kit(rng) for _ in range((n + 3) // 4)),
    }
