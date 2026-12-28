"""Plan sheet layouts for a queue of print proofs and production runs."""

from random import Random


_NO_FIT = (0, 0, 0, 0, 0, 0)


def _run(w, h, x, y, bleed, gap, upright, qty):
    # A grid of c boxes needs c - 1 internal gaps.
    w += gap
    h += gap
    allowance = 2 * bleed + gap
    x += allowance
    y += allowance
    across, down = w // x, h // y
    per_sheet = across * down
    turn = 0
    if not upright or not per_sheet:
        cols, rows = w // y, h // x
        rotated = cols * rows
        if rotated > per_sheet:
            turn, across, down, per_sheet = 1, cols, rows, rotated
    if not per_sheet:
        return _NO_FIT
    sheets = (qty + per_sheet - 1) // per_sheet
    return turn, across, down, 1000, sheets, sheets * per_sheet - qty


def _proof(w, h, x, y, notes, minimum, upright, qty):
    # One trimmed page per proof sheet, with notes below the image.
    w *= 1000
    h = (h - notes) * 1000
    scale = min(1000, w // x, h // y)
    turn = 0
    if scale < 1000 and (not upright or scale < minimum):
        rotated = min(1000, w // y, h // x)
        if rotated > scale:
            scale, turn = rotated, 1
    if scale < minimum:
        return _NO_FIT
    return turn, 1, 1, scale, qty, 0


def compute(row):
    w = row[2] - 2 * row[4]
    h = row[3] - row[5] - row[6]
    if w <= 0 or h <= 0:
        return _NO_FIT
    if row[0]:
        return _proof(w, h, row[7], row[8], row[11], row[12], row[1], row[13])
    return _run(w, h, row[7], row[8], row[9], row[10], row[1], row[13])


def special(rows, requests):
    """Unpack each complete ticket once and dispatch directly to its planner."""
    answers = []
    append = answers.append
    for proof, upright, sw, sh, side, lead, tail, x, y, bleed, gap, notes, floor, qty in rows:
        w = sw - 2 * side
        h = sh - lead - tail
        if w <= 0 or h <= 0:
            append(_NO_FIT)
        elif proof:
            append(_proof(w, h, x, y, notes, floor, upright, qty))
        else:
            append(_run(w, h, x, y, bleed, gap, upright, qty))
    return tuple(answers)


def cases(seed):
    rng = Random(seed)

    def draw(n):
        return int(n * rng.random())

    def choose(values):
        return values[draw(len(values))]

    # Fixed sheet and press settings for each batch of standard orders.
    presses = ((3200, 4500, 40, 110, 50), (2970, 4200, 45, 90, 45),
               (3300, 4800, 60, 130, 60), (2500, 3500, 35, 80, 35))
    trims = ((900, 550), (1480, 1050), (2100, 990), (1480, 2100),
             (2100, 2970), (850, 550), (1000, 1500), (2970, 4200))
    ordinary = []
    for _ in range(16):
        press = choose(presses)
        for _ in range(12):
            x, y = choose(trims)
            if draw(4) == 0:
                x, y = y, x
            priority = draw(2)
            settings = press + (x, y, choose((0, 20, 30)), choose((0, 15, 30)),
                                choose((200, 300, 450)), choose((600, 750, 900)))
            if draw(3) == 0:
                ordinary.append((1, priority) + settings + (1 + draw(3),))
            ordinary.append((0, priority) + settings + (choose((50, 100, 250, 500, 1000)),))

    # Mixed custom jobs on different stock, including near-limit artwork.
    adverse = []
    for _ in range(256):
        proof = draw(2)
        adverse.append((proof, draw(2), 2100 + draw(1601), 2900 + draw(2201),
                        25 + draw(66), 50 + draw(111), 30 + draw(61),
                        600 + draw(3001), 600 + draw(4201), draw(41), draw(51),
                        100 + draw(601), 550 + draw(451),
                        1 + draw(4 if proof else 1500)))
    return {'ordinary': (tuple(ordinary), ()), 'adverse': (tuple(adverse), ())}
