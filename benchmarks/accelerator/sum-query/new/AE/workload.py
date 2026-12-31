"""Installed foam volume for production runs of layered equipment cases."""


SOURCE = "sum((batch[2] + batch[3]) * ply[3] * ((board[1] - 2 * board[3]) * (board[2] - 2 * board[3]) - jig[1] * jig[2] * jig[3]) for batch in batches for ply in layers if ply[0] == batch[1] for board in boards if board[0] == ply[1] for jig in jigs if ply[2] == jig[0])"


def direct(data):
    batches = data["batches"]
    layers = data["layers"]
    boards = data["boards"]
    jigs = data["jigs"]
    return sum(
        (batch[2] + batch[3]) * ply[3] *
        ((board[1] - 2 * board[3]) * (board[2] - 2 * board[3]) - jig[1] * jig[2] * jig[3])
        for batch in batches
        for ply in layers if ply[0] == batch[1]
        for board in boards if board[0] == ply[1]
        for jig in jigs if ply[2] == jig[0]
    )


def generate(seed, n):
    """Create reproducible case designs and batches using millimetres."""
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("n must be an integer from 1 to 8192")
    state = seed % 2_147_483_646 + 1

    def draw(limit):
        nonlocal state
        state = 16_807 * state % 2_147_483_647
        return state * limit // 2_147_483_647

    models = max(1, n // 5)
    limit = min(5, n // models)
    pads = min(2, limit - 1)
    boards = []
    for code in range((models + 1) // 2):
        width = 300 + 25 * draw(13)
        height = 200 + 25 * draw(9)
        trim = 3 + draw(6)
        boards.append((code, width + 2 * trim, height + 2 * trim, trim))

    # A zero-hole template supplies solid bottom and lid pads.
    jigs = [(0, 0, 0, 0)] if pads else []
    layers = []
    for design in range(models):
        code, raw_width, raw_height, trim = boards[design // 2]
        holes = 1 + draw(4)
        web = 15 + draw(11)
        # Leave intact foam around and between all pockets in a single row.
        width = (raw_width - 2 * trim - (holes + 1) * web) // holes
        height = raw_height - 2 * trim - 2 * web - 5 * draw(10)
        jig = design + 1
        jigs.append((jig, holes, width, height))
        if pads:
            layers.append((design, code, 0, 10))
        thickness = (10, 15, 20)[draw(3)]
        for _ in range(1 + draw(limit - pads)):
            layers.append((design, code, jig, thickness))
        if pads == 2:
            layers.append((design, code, 0, 15))

    batches = []
    for number in range(n):
        design = number % models
        cases = 2 + draw(49)
        spares = cases // 20 + draw(2)
        batches.append((number, design, cases, spares))
    return {"batches": tuple(batches), "layers": tuple(layers),
            "boards": tuple(boards), "jigs": tuple(jigs)}
