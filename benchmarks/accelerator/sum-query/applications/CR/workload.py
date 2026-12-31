"""Estimate storage for self-contained lamp catalogue previews."""

SOURCE = "sum(fixture[2] + fixture[3] + shade[2] + shade[3] + finish[1] + finish[2] + finish[3] + 4 * scene[1] * scene[2] * scene[3] for fixture in fixtures for shade in shades if fixture[0] == shade[0] for finish in finishes if finish[0] == fixture[1] for scene in scenes if shade[1] <= scene[0])"


def direct(data):
    fixtures = data["fixtures"]
    shades = data["shades"]
    finishes = data["finishes"]
    scenes = data["scenes"]
    return sum(
        fixture[2] + fixture[3] + shade[2] + shade[3]
        + finish[1] + finish[2] + finish[3]
        + 4 * scene[1] * scene[2] * scene[3]
        for fixture in fixtures
        for shade in shades if fixture[0] == shade[0]
        for finish in finishes if finish[0] == fixture[1]
        for scene in scenes if shade[1] <= scene[0]
    )


def generate(seed, n):
    """Build a catalogue with n shades and a smaller set of shared parts."""
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("n must be an integer from 1 to 8192")

    state = seed & 0xFFFFFFFF

    def draw(bound):
        nonlocal state
        state = (1664525 * state + 1013904223) & 0xFFFFFFFF
        return (state * bound) >> 32

    # Across the catalogue several fixture bodies use the same fitting.
    fittings = (n + 11) // 12
    bodies = (n + 1) // 2
    families = (bodies + 3) // 4
    fixtures = tuple(
        (i % fittings, i // 4, 80000 + draw(360000), 12000 + draw(90000))
        for i in range(bodies)
    )

    shades = []
    for i in range(n):
        diameter = 10 * (16 + draw(49))
        mesh = 120 * diameter + draw(140000)
        fabric = 32000 + draw(280000)
        shades.append((i % fittings, diameter, mesh, fabric))

    # Each finish family carries up to three material variants.
    finishes = tuple(
        (i % families, 40000 + draw(90000), 24000 + draw(64000), 8000 + draw(24000))
        for i in range(min(n, 3 * families))
    )

    # One wide scene accommodates every shade. Tighter crops vary by scene.
    scenes = []
    for i in range(n.bit_length()):
        limit = 640 if i == 0 else 10 * (20 + draw(44))
        views = 1 + draw(8)
        scale = 32 * (1 + draw(4))
        scenes.append((limit, views, 4 * scale, 3 * scale))

    return {
        "fixtures": fixtures,
        "shades": tuple(shades),
        "finishes": finishes,
        "scenes": tuple(scenes),
    }
