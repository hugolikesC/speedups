"""Strength margins for a rotating party in a five-gate training arena."""


def _gate(focus, training, hardening, armour):
    return (
        (0, 1, 0, 0, 0, 0, 0),
        (0, 0, 1, 0, 0, 0, 0),
        (1, 0, 0, 0, 0, 0, training),
        (0, 0, 0, 0, 1, 0, 0),
        (0, 0, 0, 1, 0, 0, hardening),
        (focus, 1, 0, -1, 0, 1, -armour),
    )


def generate(seed, ticks):
    # Fixed bit positions select starting strengths and small gate variations.
    profile = 6364136223846793005 * seed + 1442695040888963407
    state = (
        12 + (profile & 7),
        15 + ((profile >> 3) & 7),
        13 + ((profile >> 6) & 7),
        26 + ((profile >> 9) & 15),
        25 + ((profile >> 13) & 15),
        0,
    )
    profile >>= 17
    gates = []
    for focus, training, hardening, armour in (
        (1, 2, 2, 1), (2, 1, 4, 8), (1, 3, 3, 3), (1, 2, 4, 2), (2, 2, 5, 9)
    ):
        card = profile & 31
        profile >>= 5
        gates.append(_gate(focus, training + (card & 1),
                           hardening + ((card >> 1) & 1), armour + ((card >> 2) & 7)))
    return state, tuple(gates), ticks


def direct(state, schedule, ticks):
    """Resolve every encounter in turn using the arena's six fields."""
    if not ticks:
        return state
    lead, support, reserve, guard, relief, score = state
    rules = tuple((gate[5][0], gate[5][-1], gate[2][-1], gate[4][-1])
                  for gate in schedule)
    while ticks:
        for focus, penalty, training, hardening in rules:
            score += focus * lead + support - guard + penalty
            lead, support, reserve = support, reserve, lead + training
            guard, relief = relief, guard + hardening
            ticks -= 1
            if not ticks:
                break
    return lead, support, reserve, guard, relief, score
