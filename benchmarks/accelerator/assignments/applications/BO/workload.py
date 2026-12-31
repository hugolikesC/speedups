"""Distance and time meters for a delivery cart on a three-stop circuit."""

from random import Random


NAMES = (
    "blocks", "next_blocks", "third_blocks",
    "crates", "next_crates", "third_crates",
    "distance_m", "elapsed_s",
)

SOURCE = """distance_m += 100 * blocks
elapsed_s += 20 * blocks + 15 * crates + 45
blocks, next_blocks, third_blocks = next_blocks, third_blocks, blocks
crates, next_crates, third_crates = next_crates, third_crates, crates"""


def generate(seed):
    """Start at the dispatch point after zero to twelve completed circuits."""
    rng = Random(seed)
    lengths = tuple(rng.randint(2, 15) for _ in range(3))
    loads = tuple(rng.randint(1, 9) for _ in range(3))
    laps = rng.randint(0, 12)
    metres = 100 * sum(lengths)
    seconds = metres // 5 + 15 * sum(loads) + 3 * 45
    return lengths + loads + (laps * metres, laps * seconds)


def direct(state, ticks):
    """Advance one leg per tick, including the exchange at its destination."""
    (blocks, next_blocks, third_blocks, crates, next_crates, third_crates,
     distance_m, elapsed_s) = state
    for _ in range(ticks):
        distance_m += 100 * blocks
        elapsed_s += 20 * blocks + 15 * crates + 45
        blocks, next_blocks, third_blocks = next_blocks, third_blocks, blocks
        crates, next_crates, third_crates = next_crates, third_crates, crates
    return (blocks, next_blocks, third_blocks, crates, next_crates, third_crates,
            distance_m, elapsed_s)
