"""Count shelf-days at a collection depot with alternating deliveries."""

from random import Random


NAMES = (
    "standard", "bulky", "next_standard", "next_bulky",
    "held_standard", "held_bulky", "older_bulky", "shelf_days",
)

SOURCE = (
    "shelf_days += standard + held_standard + 2 * (bulky + held_bulky + older_bulky)\n"
    "held_standard, held_bulky, older_bulky = standard, bulky, held_bulky\n"
    "standard, bulky, next_standard, next_bulky = next_standard, next_bulky, standard, bulky"
)


def generate(seed):
    rng = Random(seed)
    # Two opening deliveries precede the regular alternating manifests.
    older_standard = rng.randint(4, 28)
    older_bulky = rng.randint(0, 10)
    held_standard = rng.randint(6, 36)
    held_bulky = rng.randint(0, 12)
    shelf_days = 2 * (older_standard + 2 * older_bulky) + held_standard + 2 * held_bulky
    return (
        rng.randint(18, 48), rng.randint(3, 14),
        rng.randint(6, 24), rng.randint(0, 7),
        held_standard, held_bulky, older_bulky, shelf_days,
    )


def direct(state, ticks):
    (
        standard, bulky, next_standard, next_bulky,
        held_standard, held_bulky, older_bulky, shelf_days,
    ) = state
    for _ in range(ticks):
        shelf_days += standard + held_standard + 2 * (bulky + held_bulky + older_bulky)
        held_standard, held_bulky, older_bulky = standard, bulky, held_bulky
        standard, bulky, next_standard, next_bulky = next_standard, next_bulky, standard, bulky
    return (
        standard, bulky, next_standard, next_bulky,
        held_standard, held_bulky, older_bulky, shelf_days,
    )
