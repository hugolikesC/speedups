"""Exact project totals for the six-table build-job schema."""


def _platforms(compilers, runners, sdks):
    kits = {}
    for weight, _, abi, _ in sdks:
        count, total = kits.get(abi, (0, 0))
        kits[abi] = count + 1, total + weight

    builds = {}
    for weight, abi, _, platform in compilers:
        hit = kits.get(abi)
        if hit is not None:
            count, total = builds.get(platform, (0, 0))
            builds[platform] = count + hit[0], total + weight * hit[1]
    if not builds:
        return {}

    # Each runner extends every compatible build on its platform.
    platforms = {}
    for weight, _, platform, _ in runners:
        hit = builds.get(platform)
        if hit is not None:
            count, total = platforms.get(platform, (0, 0))
            platforms[platform] = count + hit[0], total + weight * hit[1]
    return platforms


def _targets(modes, tests):
    # Flush each run once. A returning key resumes its earlier totals.
    suites = {}
    current = tests[0][3]
    count = total = 0
    for weight, _, _, suite in tests:
        if suite != current:
            suites[current] = count, total
            current = suite
            count, total = suites.get(suite, (0, 0))
        count += 1
        total += weight
    suites[current] = count, total

    targets = {}
    find = suites.get
    current = None
    count = total = 0
    for weight, target, _, suite in modes:
        hit = find(suite)
        if hit is None:
            continue
        if target != current:
            if count:
                targets[current] = count, total
            current = target
            count, total = targets.get(target, (0, 0))
        count += hit[0]
        total += weight * hit[1]
    if count:
        targets[current] = count, total
    return targets


def solve(tables, edges, group):
    """Return ordered project counts and sums, retaining zero-weight matches."""
    if group != 3 or edges != ((0, 1, 3), (0, 2, 1), (0, 1, 2), (1, 1, 2), (2, 3, 3)):
        raise ValueError("expected the BP build-job schema")
    if not all(tables):
        return ()
    jobs, compilers, modes, runners, sdks, tests = tables
    platforms = _platforms(compilers, runners, sdks)
    if not platforms:
        return ()
    targets = _targets(modes, tests)
    if not targets:
        return ()

    platform_for = platforms.get
    target_for = targets.get
    projects = {}
    project_for = projects.get
    for weight, platform, target, project in jobs:
        p = platform_for(platform)
        if p is None:
            continue
        t = target_for(target)
        if t is None:
            continue
        count = p[0] * t[0]
        total = weight * p[1] * t[1]
        pair = project_for(project)
        if pair is None:
            projects[project] = [count, total]
        else:
            pair[0] += count
            pair[1] += total
    return tuple((key, n, value) for key, (n, value) in sorted(projects.items()))
