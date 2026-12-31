"""Wheelset travel recorded by a model railway exhibition fleet."""

SOURCE = "sum((run[2] * stretch[2] + run[3] * stretch[3]) * (lot[2] - lot[3]) * (coach[1] + coach[2]) for run in sessions for stretch in sections if stretch[0] == run[1] for lot in rosters if run[0] == lot[0] for coach in models if coach[0] == lot[1])"


def direct(data):
    sessions = data["sessions"]
    sections = data["sections"]
    rosters = data["rosters"]
    models = data["models"]
    return sum((run[2] * stretch[2] + run[3] * stretch[3]) * (lot[2] - lot[3]) * (coach[1] + coach[2]) for run in sessions for stretch in sections if stretch[0] == run[1] for lot in rosters if run[0] == lot[0] for coach in models if coach[0] == lot[1])


def generate(seed, n):
    """Generate track measurements, fleet allocations and completed laps."""
    state = seed & 0xffffffff

    def choose(count):
        nonlocal state
        state = (1664525 * state + 1013904223) & 0xffffffff
        return (state * count) >> 32

    layouts = (n + 5) // 6
    formations = (n + 3) // 4
    layout_base = 1000 + choose(500)
    formation_base = 4000 + choose(500)
    catalogue_base = 10000 + choose(500)
    offset = choose(n)
    wheelsets = (2, 2, 4, 4, 4, 4, 4, 6)
    curve_extra = (0, 0, 0, 75, 110, 160, 220)
    sections, rosters, models, sessions = [], [], [], []

    for i in range(n):
        # Most coaches have two bogies with two axles each. Lighting can
        # collect power through a subset of the wheelsets.
        axles = wheelsets[choose(len(wheelsets))]
        pickup = (0, 0, 2, axles)[choose(4)]
        length = 35 * axles + 35 + choose(66)
        models.append((catalogue_base + i, axles - pickup, pickup, length))

        # The loops share straights. An outer curve covers more track.
        layout = layout_base + i % layouts
        section = 1 + i // layouts
        inner = 600 + 50 * choose(33)
        outer = inner + curve_extra[choose(len(curve_extra))]
        sections.append((layout, section, inner, outer))

        # Neighbouring formations reuse some designs from the catalogue.
        formation = i % formations
        position = i // formations
        model_id = catalogue_base + (offset + 2 * formation + position) % n
        in_use = (1, 1, 1, 2, 2, 3)[choose(6)]
        spares = 1 if choose(5) == 0 else 0
        rosters.append((formation_base + formation, model_id, in_use + spares, spares))

        laps = 2 + choose(21)
        inside = choose(laps + 1)
        sessions.append((formation_base + choose(formations), layout_base + choose(layouts),
                         inside, laps - inside))

    return {"sessions": tuple(sessions), "sections": tuple(sections),
            "rosters": tuple(rosters), "models": tuple(models)}
