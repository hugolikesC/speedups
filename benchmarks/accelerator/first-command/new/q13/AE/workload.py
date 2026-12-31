"""Count available ways to pick materials for one library shelf refit."""


SOURCE = "sum(shelf[3] * (liner[1] * liner[2] - liner[3]) * (rail[1] * rail[2] - rail[3]) * (kit[1] * kit[2] - kit[3]) for shelf in shelves for liner in liners if liner[0] == shelf[0] for rail in rails if rail[0] >= shelf[1] for kit in kits if kit[0] == shelf[2])"


def direct(data):
    shelves = data["shelves"]
    liners = data["liners"]
    rails = data["rails"]
    kits = data["kits"]
    return sum(shelf[3] * (liner[1] * liner[2] - liner[3])
               * (rail[1] * rail[2] - rail[3])
               * (kit[1] * kit[2] - kit[3])
               for shelf in shelves
               for liner in liners if liner[0] == shelf[0]
               for rail in rails if rail[0] >= shelf[1]
               for kit in kits if kit[0] == shelf[2])


def generate(seed, n):
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("expected between one and 8192 bays")
    state = (seed * 69069 + 17) % (1 << 32)

    def draw(limit):
        nonlocal state
        state = (1664525 * state + 1013904223) % (1 << 32)
        return (state * limit) >> 32

    def lot(measurement, sizes):
        per_carton = sizes[draw(len(sizes))]
        cartons = 1 + draw(3)
        issued = draw(per_carton) if draw(3) else 0
        return measurement, cartons, per_carton, issued

    def receipts(lots):
        # Incoming shipments are filed separately from the bay survey.
        for i in range(len(lots) - 1, 0, -1):
            j = draw(i + 1)
            lots[i], lots[j] = lots[j], lots[i]
        return tuple(lots)

    # Shelf depth, clear span and board thickness in millimetres.
    profiles = (
        (200, 750, 18), (250, 750, 18), (250, 900, 18),
        (250, 900, 22), (300, 900, 22), (300, 900, 25),
        (300, 1000, 25), (350, 1200, 25), (400, 900, 25),
    )
    shelves, liners, rails, kits = [], [], [], []
    for _ in range(n):
        # The most common bay is a 900 mm bookcase for circulating stock.
        depth, span, thickness = profiles[2 if draw(4) == 0 else draw(len(profiles))]
        shelves.append((depth, span, thickness, 1 + draw(6)))
        # Stock is ordered against the survey, then pooled for the next pick.
        liners.append(lot(depth, (4, 6, 8)))
        rails.append(lot(span if draw(5) < 3 else 1200, (5, 10, 12)))
        kits.append(lot(thickness, (6, 10, 20)))
    return {"shelves": tuple(shelves), "liners": receipts(liners),
            "rails": receipts(rails), "kits": receipts(kits)}
