"""Compare restart times for two presses before the end of a shift.

A kit needs one cover and two inserts. The presses run at matching kit
rates, but the cover press has about half a bundle more work in hand.
For each possible restart time, two seconds apart, the shop quotes an
automatic check or a manual reconciliation. The manual quote includes
scanning every complete cover bundle. The sum of quotes in cents is
used to price a restart window when each time is equally likely.
"""

from random import Random


def generate(seed, n, h):
    rng = Random(seed)
    kits = rng.choice((20, 25, 30))
    covers_per_second = rng.randint(3, 5)
    partial = rng.randrange(kits // 2)
    covers_ready = partial + kits // 2
    inserts_ready = 2 * partial + 1
    auto_cents = rng.randint(2, 6)
    manual_cents = rng.randint(40, 80)
    scan_cents = rng.randint(1, 4)
    return (
        2 * n,
        covers_per_second, covers_ready, kits,
        2 * covers_per_second, inserts_ready, 2 * kits,
        auto_cents, manual_cents, scan_cents,
    )


def total(
    seconds_left,
    cover_rate, covers_ready, cover_bundle,
    insert_rate, inserts_ready, insert_bundle,
    auto_cents, manual_cents, scan_cents,
):
    cents = 0
    for seconds in range(seconds_left, 0, -2):
        if (
            (cover_rate * seconds + covers_ready) // cover_bundle
            > (insert_rate * seconds + inserts_ready) // insert_bundle
        ):
            cents += manual_cents + scan_cents * (
                (cover_rate * seconds + covers_ready) // cover_bundle
            )
        else:
            cents += auto_cents
    return cents


def check(
    seconds_left,
    cover_rate, covers_ready, cover_bundle,
    insert_rate, inserts_ready, insert_bundle,
    auto_cents, manual_cents, scan_cents,
):
    # Add production time from the shortest run to the longest. Compare
    # loose insert counts with the number needed for all complete covers.
    manual_checks = 0
    bundles_scanned = 0
    checks = (seconds_left + 1) // 2
    first = 1 if seconds_left % 2 else 2
    covers = covers_ready + first * cover_rate
    inserts = inserts_ready + first * insert_rate
    for _ in range(checks):
        stacks = covers // cover_bundle
        if inserts < stacks * insert_bundle:
            manual_checks += 1
            bundles_scanned += stacks
        covers += 2 * cover_rate
        inserts += 2 * insert_rate
    return (
        (checks - manual_checks) * auto_cents
        + manual_checks * manual_cents
        + bundles_scanned * scan_cents
    )
