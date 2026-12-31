"""Exposure to a late publisher mark on board game print runs."""

SOURCE = "sum(review[3] * (fee[2] + fee[3] * (sheet[2] * (run[2] + run[3]) + sheet[3])) for run in printings for sheet in artwork if sheet[0] == run[0] for fee in charges if fee[0] == sheet[1] for review in reviews if review[2] > run[1])"


def direct(data):
    printings = data["printings"]
    artwork = data["artwork"]
    charges = data["charges"]
    reviews = data["reviews"]
    return sum(review[3] * (fee[2] + fee[3] * (sheet[2] * (run[2] + run[3]) + sheet[3]))
               for run in printings
               for sheet in artwork if sheet[0] == run[0]
               for fee in charges if fee[0] == sheet[1]
               for review in reviews if review[2] > run[1])


def generate(seed, n):
    if not 1 <= n <= 8192:
        raise ValueError("expected between 1 and 8192 rows per table")
    # Fixed integer stream and explicit shuffling keep generation portable.
    state = (seed ^ 0x5CB1E87A) & 0xFFFFFFFF

    def draw(width):
        nonlocal state
        state = (1664525 * state + 1013904223) & 0xFFFFFFFF
        return (width * state) >> 32

    def mix(rows):
        for i in range(len(rows) - 1, 0, -1):
            j = draw(i + 1)
            rows[i], rows[j] = rows[j], rows[i]
        return tuple(rows)

    editions = (n + 3) // 4
    tariffs = (n + 2) // 3
    printings, artwork, charges, reviews = [], [], [], []
    for i in range(n):
        # Two core runs and artwork components per edition where available.
        # Extra printings and extra components can favour different editions.
        title = i % editions if i < 2 * editions else draw(editions)
        art_title = i % editions if i < 2 * editions else draw(editions)
        cartons = 20 + draw(201)
        lock = 7 + 14 * (i % 5) + draw(7)
        printings.append((title, lock, 24 * cartons, 24 * (1 + cartons // 50)))

        tariff = i % tariffs if i < 2 * tariffs else draw(tariffs)
        artwork.append((art_title, 10000 + tariff, (1, 1, 1, 2, 3, 4)[draw(6)],
                        25 * (1 + draw(4))))

        # Independent flat and per-sheet charges for press, finishing and packing.
        service, rate = divmod(i, tariffs)
        setup = (9500, 3200, 800)[service] + 50 * draw(25)
        unit = (4, 2, 1)[service] + draw((7, 4, 2)[service])
        charges.append((10000 + rate, service, setup, unit))

        submitted = 3 + draw(8)
        rounds = 1 + draw(5)
        approval = submitted + 10 + rounds * (5 + draw(4))
        reviews.append((submitted, rounds, approval, 1 + draw(6)))

    return {"printings": mix(printings), "artwork": mix(artwork),
            "charges": mix(charges), "reviews": mix(reviews)}
