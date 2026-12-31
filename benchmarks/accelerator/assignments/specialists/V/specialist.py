"""Advance the alternating newspaper press by counting complete pairs."""


def advance(state, ticks):
    if ticks == 0:
        return tuple(state)

    bundles, rejects, next_bundles, next_rejects, _, printed, packed = state
    pairs = ticks // 2
    bundle_count = pairs * (bundles + next_bundles)
    waste = pairs * (rejects + next_rejects)
    if ticks & 1:
        bundle_count += bundles
        waste += rejects
        bundles, rejects, next_bundles, next_rejects = (
            next_bundles, next_rejects, bundles, rejects
        )

    saleable = 25 * bundle_count
    # Each completed edition moves to the second position.
    last_run = 25 * next_bundles + next_rejects
    return (
        bundles, rejects, next_bundles, next_rejects,
        last_run, printed + saleable + waste, packed + saleable,
    )
