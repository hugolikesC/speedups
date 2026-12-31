"""Net crate capacity carried along complete household moving routes."""


SOURCE = "sum(line[2] * leg[3] * (crate[1] - 2 * pad[1]) * (crate[2] - 2 * pad[2]) * (crate[3] - 2 * pad[3]) for line in manifest for crate in models if crate[0] == line[1] for pad in linings if pad[0] == line[3] for leg in legs if line[0] == leg[2])"


def direct(data):
    manifest = data["manifest"]
    models = data["models"]
    linings = data["linings"]
    legs = data["legs"]
    return sum(
        line[2] * leg[3] * (crate[1] - 2 * pad[1])
        * (crate[2] - 2 * pad[2]) * (crate[3] - 2 * pad[3])
        for line in manifest
        for crate in models if crate[0] == line[1]
        for pad in linings if pad[0] == line[3]
        for leg in legs if line[0] == leg[2]
    )


def generate(seed, n):
    if not 1 <= n <= 8192:
        raise ValueError("Expected 1 to 8192 manifest lines")

    # Park-Miller recurrence with an integer seed and a nonzero state.
    state = 1 + seed % 2147483646

    def draw(bound):
        nonlocal state
        state = state * 48271 % 2147483647
        return state % bound

    # Model number and internal length, width and height in centimetres.
    models = (
        (31, 40, 30, 25), (32, 55, 37, 32), (36, 60, 40, 40),
        (41, 65, 50, 45), (43, 80, 60, 50), (52, 60, 55, 115),
        (59, 100, 70, 16), (61, 110, 55, 45),
    )[:n]
    # Lining code and thickness at each end, side and horizontal face.
    linings = (
        (10, 0, 0, 0), (11, 1, 1, 1), (12, 2, 2, 3),
        (15, 4, 2, 2), (18, 3, 3, 4),
    )[:n]

    moves = max(1, n // 4)
    legs = []
    manifest = []
    for i in range(moves):
        move = 4100 + i
        # Each move passes through one or two depots when space permits.
        segments = min(n, 2 + draw(2))
        origin = 10000 + i
        for j in range(segments):
            destination = 20000 + i if j == segments - 1 else 50 * j + 1 + draw(50)
            legs.append((origin, destination, move, 5 + draw(196)))
            origin = destination

        # One line per packed lot. More compact models come in larger lots.
        for _ in range(n // moves + (i < n % moves)):
            model = draw(len(models))
            lining = linings[draw(len(linings))][0]
            count = 1 + draw(10 if model < 4 else 4)
            manifest.append((move, models[model][0], count, lining))

    return {
        "manifest": tuple(manifest),
        "models": models,
        "linings": linings,
        "legs": tuple(legs),
    }
