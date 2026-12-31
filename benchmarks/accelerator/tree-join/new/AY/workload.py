"""Compare the source watch lists of two local build configurations."""

from random import Random


def generate(seed, n):
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("Expected an integer from 1 through 8192")
    rng = Random(seed)
    module_count = max(1, n // rng.randint(12, 20))
    module_budget = n // module_count
    modules, bindings, suites = [], [], []
    owner_pool = []
    target_count = 0
    package = 0

    while len(modules) < module_count:
        first = len(modules)
        stop = min(module_count, first + rng.randint(3, 7))
        targets = range(target_count, target_count + min(module_budget, rng.randint(2, 4)))
        target_count = targets.stop
        for module in range(first, stop):
            common = int(module == first)
            modules.append((1, module, package, common))
            owner_pool.extend((module,) * (3 if common else 1))

            # A common library feeds every local target. Each other module
            # has one required target and can also serve additional targets.
            primary = rng.choice(targets)
            for target in targets:
                if common or target == primary or rng.randrange(4) == 0:
                    bindings.append((1, target, len(bindings), module))

            kinds = min(module_budget, rng.choice((1, 1, 1, 2, 2, 3)))
            for kind in range(kinds):
                repeats = 2 if kind and rng.randrange(4) == 0 else 1
                suites.append((repeats, module, len(suites), kind))
        package += 1

    # Assign one file to every module before drawing the rest. The weight
    # is the signed membership change between the two watch lists.
    files = []
    for file_id in range(n):
        owner = file_id if file_id < module_count else rng.choice(owner_pool)
        delta = rng.choice((-1, 0, 0, 0, 0, 0, 0, 1, 1))
        language = rng.choice((0, 0, 0, 1, 2))
        files.append((delta, file_id, owner, language))

    profiles = []
    for target in range(target_count):
        modes = min(n // target_count, rng.choice((1, 2, 2, 2, 3)))
        for mode in range(modes):
            profiles.append((1, len(profiles), target, mode))

    shards = []
    for _, _, suite, _ in suites:
        tests = rng.randint(8, 200)
        parts = min(n // len(suites), (tests + 49) // 50)
        size, extra = divmod(tests, parts)
        for part in range(parts):
            shards.append((1, part, size + int(part < extra), suite))

    tables = tuple(map(tuple, (modules, files, bindings, suites, profiles, shards)))
    edges = ((0, 1, 2), (0, 1, 3), (0, 1, 1), (2, 1, 2), (3, 2, 3))
    return tables, edges, 2
