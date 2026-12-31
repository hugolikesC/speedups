"""Ink deposited by a set of rectangular stencil calibration prints."""

SOURCE = "sum((width + pitch * across) * (height + pitch * (outline - across)) * (film + rise * (level - outline)) for level in range(n) for outline in range(level + 1) for across in range(outline + 1))"


def generate(seed, n):
    params = {"n": n}
    for name, choices in (
        ("width", (100, 125, 160, 200, 250)),
        ("height", (100, 200, 250, 300, 400)),
        ("pitch", (10, 20, 25, 50)),
        ("film", (8, 10, 12, 15)),
        ("rise", (1, 2, 5)),
    ):
        seed, index = divmod(seed, len(choices))
        params[name] = choices[index]
    return params


def direct(params):
    n = params["n"]
    width = params["width"]
    height = params["height"]
    pitch = params["pitch"]
    film = params["film"]
    rise = params["rise"]
    return sum((width + pitch * across) * (height + pitch * (outline - across)) * (film + rise * (level - outline)) for level in range(n) for outline in range(level + 1) for across in range(outline + 1))


def specialist(params):
    n = params["n"]
    width = params["width"]
    height = params["height"]
    pitch = params["pitch"]
    film = params["film"]
    rise = params["rise"]

    # Group the expansion by the number of distinct step indices.
    area = width * height
    edge = pitch * (width + height)
    square = pitch * pitch
    base = area * film
    single = edge * film + area * rise
    pair = square * film + edge * rise
    triple = square * rise

    # The four weights are C(n+2,3) through C(n+2,6).
    tail = 6 * pair + (n - 3) * triple
    tail = 30 * single + (n - 2) * tail
    tail = 120 * base + (n - 1) * tail
    return n * (n + 1) * (n + 2) * tail // 720
