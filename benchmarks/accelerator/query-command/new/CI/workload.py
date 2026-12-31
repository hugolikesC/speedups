"""Cost of replaying phone case finishing orders under compatible quotes."""


SOURCE = "sum((batch[1] + batch[2]) * (batch[3] * quote[1] + quote[2]) + quote[3] + ((batch[1] + batch[2]) * batch[3] * profile[1] + profile[2] + profile[3]) * rate[1] + rate[2] - rate[3] for batch in batches for quote in coatings if quote[0] == batch[0] for profile in profiles for rate in tariffs if rate[0] == profile[0])"


def direct(data):
    batches = data["batches"]
    coatings = data["coatings"]
    profiles = data["profiles"]
    tariffs = data["tariffs"]
    return sum((batch[1] + batch[2]) * (batch[3] * quote[1] + quote[2]) + quote[3] + ((batch[1] + batch[2]) * batch[3] * profile[1] + profile[2] + profile[3]) * rate[1] + rate[2] - rate[3] for batch in batches for quote in coatings if quote[0] == batch[0] for profile in profiles for rate in tariffs if rate[0] == profile[0])


def generate(seed, n):
    """Each archived job supplies one observation to each of the four tables."""
    cursor = seed % 2147483646 + 1

    def pick(limit):
        nonlocal cursor
        cursor = cursor * 48271 % 2147483647
        return cursor * limit // 2147483647

    families = (1, 1, 1, 1, 2, 2, 3, 4, 5)
    machines = (1, 1, 1, 1, 2, 2, 2, 3)
    sizes = (12, 24, 24, 36, 48, 48, 72, 96, 120)
    batches, coatings, profiles, tariffs = [], [], [], []
    for _ in range(n):
        family = families[pick(len(families))]
        machine = machines[pick(len(machines))]
        batches.append((family, sizes[pick(len(sizes))], 1 + pick(4), 1 + pick(3)))
        coatings.append((family, 3 * family + pick(7), 2 + pick(5), 50 + 5 * pick(21)))
        profiles.append((machine, 8 - 2 * machine + pick(3), 60 + 10 * pick(10), 30 + 5 * pick(9)))
        tariffs.append((machine, machine + pick(2), 100 + 10 * pick(26), 5 * pick(11)))

    # The archive keeps each supplier list in its own order.
    for records in (coatings, tariffs):
        for i in range(n - 1, 0, -1):
            j = pick(i + 1)
            records[i], records[j] = records[j], records[i]
    return {"batches": tuple(batches), "coatings": tuple(coatings),
            "profiles": tuple(profiles), "tariffs": tuple(tariffs)}
