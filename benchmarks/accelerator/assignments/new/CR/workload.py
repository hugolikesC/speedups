"""Track the opening counts of five folding fans in a theatre prop queue."""

NAMES = ("lead", "partner", "first", "second", "third", "reprises", "tour_uses")
SOURCE = (
    "lead += 2 + reprises\n"
    "partner += 1 + reprises\n"
    "lead, partner, first, second, third = first, second, third, lead, partner\n"
    "tour_uses += 3 + 2 * reprises"
)


def generate(seed):
    """Return current lifetime counts, the show setting and the tour subtotal."""
    counts = tuple(500 + ((17 + 6*i) * seed + 131*i + 47) % 1009 for i in range(5))
    reprises = seed % 4
    previous_shows = (seed // 4) % 81
    return (*counts, reprises, previous_shows * (3 + 2 * reprises))


def direct(state, ticks):
    lead, partner, first, second, third, reprises, tour_uses = state
    for _ in range(ticks):
        lead += 2 + reprises
        partner += 1 + reprises
        lead, partner, first, second, third = first, second, third, lead, partner
        tour_uses += 3 + 2 * reprises
    return lead, partner, first, second, third, reprises, tour_uses
