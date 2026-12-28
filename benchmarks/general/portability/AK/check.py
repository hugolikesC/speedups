"""Differential checks for the support worklist."""

from workload import cases, compute, special


def reference(row):
    ticket, team, owner, priority, inbound, outbound = row
    age = 43200 - max(inbound, outbound)
    if outbound >= inbound:
        if age < 72 * 60:
            return (0,) * 5
        return 1, ticket, team, owner, 72 * 60 - age
    hours = 1 if priority else 4
    limit = 60 * hours * (1 if outbound == 0 else 2)
    if age > limit:
        code = 4
    elif age < limit - 15:
        code = 2
    else:
        code = 3
    return code, ticket, team, owner, limit - age


def verify(rows, requests):
    assert type(rows) is tuple and 128 <= len(rows) <= 768
    assert type(requests) is tuple and not requests
    for row in rows:
        assert type(row) is tuple and len(row) == 6
        assert all(type(x) is int and -(1 << 30) <= x < (1 << 30) for x in row)
    expected = tuple(map(reference, rows))
    answers = tuple(map(compute, rows)), special(rows, requests)
    for values in answers:
        assert type(values) is tuple and values == expected
        assert all(type(v) is tuple and len(v) == 5
                   and all(type(x) is int for x in v) for v in values)
    return answers, expected


def boundaries():
    rows = []
    for plan, first in ((0, 240), (1, 60)):
        for agent, budget in ((0, first), (40000, 2 * first)):
            for slack in (-1, 0, 1, 14, 15, 16, budget):
                inbound = 43200 - budget + slack
                rows.append((1, 3, 0, plan, inbound, agent))
        for age in (0, 4319, 4320, 4321):
            agent = 43200 - age
            for customer in (agent, agent - 1):
                rows.append((1, 6, 8, plan, customer, agent))
    return tuple((i + 1,) + r[1:] for i, r in enumerate(rows * 3))


def main():
    saved = [verify(boundaries(), ())]
    for seed in (1, 2):
        jobs = cases(seed)
        assert tuple(jobs) == ("ordinary", "adverse")
        assert jobs == cases(seed)
        for name, job in jobs.items():
            assert type(job) is tuple and len(job) == 2
            answers, expected = verify(*job)
            saved.append((answers, expected))
            saved.append(verify(job[0][::-1], ()))
            print(seed, name, tuple(sum(v[0] == i for v in expected) for i in range(5)))
        normal, burst = jobs["ordinary"][0], jobs["adverse"][0]
        assert len(normal) == len(burst) and normal != burst
        for a, b in zip(normal, burst):
            assert a[:4] == b[:4] and a[5] == b[5]
            assert a == b or a[4] <= a[5] < b[4]
    for answers, expected in saved:
        assert answers[0] == answers[1] == expected
    print("OK")


if __name__ == "__main__":
    main()
