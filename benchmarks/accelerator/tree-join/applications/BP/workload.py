"""Local build requests and compatible compiler, runner and test choices."""

from random import Random


def _options(rng, n, keys, limit):
    """Offer at least one option per key without exceeding the table budget."""
    cap = min(limit, n // len(keys))
    for key in keys:
        for option in range(rng.randint(1, cap)):
            yield key, option


def generate(seed, n):
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("Expected 1 to 8192 build requests")
    rng = Random(seed)
    platforms = range(min(n, rng.randint(2, 6)))
    targets = range(max(1, n // rng.randint(4, 9)))
    project_size = rng.randint(3, 8)

    def weight():
        return rng.choice((-2, -1, -1, 0, 1, 1, 1, 1, 2))

    # A retry is a separate request even when all four fields are identical.
    jobs = []
    for _ in range(n):
        if jobs and rng.randrange(10) == 0:
            jobs.append(rng.choice(jobs))
            continue
        platform = 0 if rng.randrange(2) else rng.choice(platforms)
        target = rng.choice(targets)
        jobs.append((weight(), platform, target, target // project_size))

    # Releases on one platform can share an application binary interface.
    compilers = tuple(
        (weight(), 2 * platform + release % 2, release, platform)
        for platform, release in _options(rng, n, platforms, 3)
    )
    # Targets in the same project share a test suite for a given build mode.
    modes = tuple(
        (weight(), target, mode, 3 * (target // project_size) + mode)
        for target, mode in _options(rng, n, targets, 3)
    )
    runners = tuple(
        (weight(), 2 * platform + slot // 2, platform, slot % 2)
        for platform, slot in _options(rng, n, platforms, 4)
    )

    abis = sorted({row[1] for row in compilers})
    suites = sorted({row[3] for row in modes})
    sdks = tuple(
        (weight(), 3 * abi + revision, abi, revision)
        for abi, revision in _options(rng, n, abis, 3)
    )
    tests = tuple(
        (weight(), 4 * suite + variant, variant, suite)
        for suite, variant in _options(rng, n, suites, 4)
    )

    tables = (tuple(jobs), compilers, modes, runners, sdks, tests)
    edges = ((0, 1, 3), (0, 2, 1), (0, 1, 2), (1, 1, 2), (2, 3, 3))
    return tables, edges, 3
