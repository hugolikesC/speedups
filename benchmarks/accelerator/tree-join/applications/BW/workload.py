"""Freight audit options for a batch of package status records."""

from random import Random


def _factor(rng):
    return 2 if rng.randrange(5) == 0 else 1


def _statuses(rng, n, packages):
    previous = None
    for _ in range(n):
        if previous is not None and rng.randrange(20) == 0:
            yield previous
            continue
        # Confirmed events add credit, pending ones count, reversals subtract.
        credit = rng.choice((1, 1, 1, 1, 1, 1, 1, 1, 0, -1))
        previous = (credit, rng.randrange(12), rng.randrange(4), rng.randrange(packages))
        yield previous


def generate(seed, n):
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("Expected 1 to 8192 status records")
    rng = Random(seed)
    package_count = rng.randint((n + 2) // 3, (n + 1) // 2)
    load = rng.randint(4, 9)
    manifest_count = (package_count + load - 1) // load
    warehouse_count = (manifest_count + 7) // 8
    pool_count = (warehouse_count + 1) // 2
    class_count = min(8, (package_count + 7) // 8)

    # Priority, origin warehouse, destination zone, manifest number.
    manifests = tuple(
        (_factor(rng), rng.randrange(warehouse_count), rng.randrange(12), number)
        for number in range(manifest_count)
    )
    # Exposure, district, warehouse number, shared review pool.
    warehouses = tuple(
        (_factor(rng), rng.randrange(6), number, number // 2)
        for number in range(warehouse_count)
    )
    # Value tier, package number, manifest number, handling class.
    packages = tuple(
        (_factor(rng), number, rng.randrange(manifest_count), rng.randrange(class_count))
        for number in range(package_count)
    )

    # Each pool has its own desk numbers. The last field identifies the shift.
    desk_cap = min(6, n // pool_count)
    desks = tuple(
        (1, pool, desk, rng.randrange(3))
        for pool in range(pool_count)
        for desk in range(rng.randint(min(2, desk_cap), desk_cap))
    )
    # Credit, reader number, processing stage, package number.
    statuses = tuple(_statuses(rng, n, package_count))
    # Severity, check number within class, handling class, checklist section.
    check_cap = min(5, n // class_count)
    checks = tuple(
        (_factor(rng), item, kind, rng.randrange(4))
        for kind in range(class_count)
        for item in range(rng.randint(1, check_cap))
    )

    tables = (manifests, warehouses, packages, desks, statuses, checks)
    edges = ((0, 1, 2), (0, 3, 2), (1, 3, 1), (2, 1, 3), (2, 3, 2))
    return tables, edges, 2
