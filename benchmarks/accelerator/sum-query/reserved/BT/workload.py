"""Rectangular fabric cuts for a furniture cover order book."""

SOURCE = "sum(batch[0] * panel[3] * (panel[1] + 2 * batch[2]) * (panel[2] + 2 * batch[3]) for panel in covers for batch in upholstery if batch[1] == panel[0])"


def direct(data):
    covers = data["covers"]
    upholstery = data["upholstery"]
    return sum(batch[0] * panel[3] * (panel[1] + 2 * batch[2]) * (panel[2] + 2 * batch[3]) for panel in covers for batch in upholstery if batch[1] == panel[0])


def generate(seed, n):
    # Fixed integer draws keep the catalogue independent of library versions.
    state = seed & 0xffffffff

    def draw(limit):
        nonlocal state
        state = (1664525 * state + 1013904223) & 0xffffffff
        return (state * limit) >> 32

    covers = []
    styles = []
    code = 1000 + draw(8000)
    while len(covers) < n:
        remaining = n - len(covers)
        # Leave at least three panel types for the next complete style.
        kinds = remaining if remaining <= 7 else 3 + draw(min(5, remaining - 5))
        code += 1 + draw(9)
        styles.append(code)
        width = (1 + draw(3)) * (460 + draw(141))
        depth = 450 + draw(201)
        back = 420 + draw(301)
        arm = 120 + draw(101)
        drop = 160 + draw(141)
        parts = (
            (width, depth, 1),       # Seat
            (width, back, 1),        # Inside back
            (depth, arm, 2),         # Arm caps
            (width, drop, 1),        # Front skirt
            (depth, drop, 2),        # Side skirts
            (width, back + drop, 1), # Outside back
            (arm, drop, 2),          # Arm fronts
        )
        covers.extend((code, w, h, copies) for w, h, copies in parts[:kinds])

    quantities = (1, 1, 1, 1, 2, 2, 3, 4, 6, 8, 12)
    finishes = ((10, 15), (12, 20), (15, 25), (20, 30))
    upholstery = []
    for _ in range(n):
        # Earlier catalogue styles are more popular.
        style = styles[min(draw(len(styles)), draw(len(styles)))]
        side, end = finishes[draw(len(finishes))]
        upholstery.append((quantities[draw(len(quantities))], style, side, end))
    return {"covers": tuple(covers), "upholstery": tuple(upholstery)}
