"""Dry mass across a catalogue of woven rug assemblies."""

SOURCE = "sum(1000 * panel[3] + panel[0] * panel[1] * (roll[1] + glue[2] - glue[3]) + tape[2] * (2 * (panel[0] + panel[1]) + tape[1]) for panel in panels for roll in rolls if roll[0] >= panel[0] for glue in glues if glue[1] == roll[2] for tape in tapes if panel[2] == tape[0])"


def direct(data):
    panels = data["panels"]
    rolls = data["rolls"]
    glues = data["glues"]
    tapes = data["tapes"]
    return sum(
        1000 * panel[3]
        + panel[0] * panel[1] * (roll[1] + glue[2] - glue[3])
        + tape[2] * (2 * (panel[0] + panel[1]) + tape[1])
        for panel in panels
        for roll in rolls if roll[0] >= panel[0]
        for glue in glues if glue[1] == roll[2]
        for tape in tapes if panel[2] == tape[0]
    )


def generate(seed, n):
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("n must be between 1 and 8192")

    # Integer recurrence gives the same catalogue across interpreters.
    state = (seed + 73129) % 2147483646 + 1

    def draw(limit):
        nonlocal state
        state = state * 48271 % 2147483647
        return state * limit // 2147483647

    roll_count = (n + 1) // 2
    tape_count = (n + 1) // 2
    glue_count = (n + 3) // 4
    palettes = min(8, max(1, tape_count // 2))
    families = min(4, max(1, glue_count // 2))

    # Standard rug sizes in cm. Bare mass is weighed to the nearest gram.
    sizes = ((60, 90), (80, 150), (90, 150), (100, 180), (120, 180),
             (140, 200), (160, 230), (180, 240), (200, 300))
    panels = []
    first_size = draw(len(sizes))
    for i in range(n):
        width, length = sizes[(first_size + i) % len(sizes)]
        mass = (width * length * (110 + draw(151)) + 500) // 1000
        panels.append((width, length, draw(palettes), mass))

    # Usable width, dry mass per square cm, surface family and lot number.
    # The first roll is a full-width option. The others include narrower stock.
    widths = (80, 90, 100, 120, 120, 140, 160, 180, 200)
    rolls = []
    for i in range(roll_count):
        width = widths[draw(len(widths))] if i else 200
        family = i % families
        density = 35 + 12 * family + draw(31)
        rolls.append((width, density, family, i + 1))

    # Glue lot, compatible family, wet application and loss on drying.
    glues = []
    for i in range(glue_count):
        family = i % families
        wet = 12 + 2 * family + draw(18)
        loss = wet * (25 + draw(31)) // 100
        glues.append((i + 1, family, wet, loss))

    # Palette, overlap in cm, mass per cm and lot number.
    tapes = tuple((i % palettes, 4 + draw(7), 120 + draw(231), i + 1)
                  for i in range(tape_count))
    return {"panels": tuple(panels), "rolls": tuple(rolls),
            "glues": tuple(glues), "tapes": tapes}
