"""Compare warehouse and dispatch offers for book club bundles."""

SOURCE = "sum(slot[1] + slot[2] * pack[2] + slot[3] * (pack[3] + offer[3]) + offer[1] + offer[2] * pack[1] for pack in bundles for slot in shelves if pack[0] < slot[0] for offer in departures if offer[0] > pack[1])"


def direct(data):
    bundles = data["bundles"]
    shelves = data["shelves"]
    departures = data["departures"]
    return sum(slot[1] + slot[2] * pack[2] + slot[3] * (pack[3] + offer[3]) + offer[1] + offer[2] * pack[1] for pack in bundles for slot in shelves if pack[0] < slot[0] for offer in departures if offer[0] > pack[1])


def generate(seed, n):
    """Return one row per bundle, physical slot and dispatch offer."""
    # Fixed integer draws keep the catalog identical across Python versions.
    def draw(count):
        nonlocal seed
        seed = (seed * 6364136223846793005 + 1442695040888963407) & 0xffffffffffffffff
        return (seed * count) >> 64

    slim = ((10, 125), (12, 150), (15, 175), (16, 195))
    bound = ((18, 270), (20, 325), (22, 350), (25, 400),
             (28, 450), (30, 475), (35, 550), (40, 600))
    quantities = (2, 2, 3, 3, 4, 5, 6)
    openings = (50, 50, 60, 70, 70, 85, 100, 100, 120, 130, 160, 185, 210, 260)
    limits = (500, 750, 750, 1000, 1000, 1500, 1500, 2000, 2500, 3000, 4000)
    bundles, shelves, departures = [], [], []
    first = draw(2)
    for i in range(n):
        # Two packing lines interleave slim subscriptions and boxed sets.
        if i % 2 == first:
            thickness, grams = slim[draw(len(slim))]
            copies = 1 + draw(2)
        else:
            thickness, grams = bound[draw(len(bound))]
            copies = quantities[draw(len(quantities))]
        bundles.append((10 + copies * thickness, 100 + copies * grams,
                        copies, 1 + draw(12)))

        clearance = openings[draw(len(openings))]
        shelves.append((clearance, 80 + draw(121), 30 + draw(61),
                        3 + clearance // 15 + draw(6)))

        limit = limits[draw(len(limits))]
        wait = draw(5)
        departures.append((limit, 900 + limit // 3 + draw(801),
                           1 + (4 - wait) // 2 + draw(2), wait))

    return {"bundles": tuple(bundles), "shelves": tuple(shelves),
            "departures": tuple(departures)}
