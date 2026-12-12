"""Simple quadratic reference implementation with exact rational arithmetic."""

from fractions import Fraction as F


def ratio(p, d):
    w = objective = total = 0
    answer = F(0)
    for i in sorted(range(len(p)), key=d.__getitem__):
        w += p[i]
        objective += p[i] * w
        total += p[i] * d[i]
        answer = max(answer, F(objective, total))
    return answer


def targets(p, d, r):
    capacities = [r * x - F(w, 2) for w, x in zip(p, d)]
    order = tuple(sorted(range(len(p)), key=capacities.__getitem__))
    mass = sum(p)
    need = F(mass * mass, 2)
    for i in order:
        ceiling = need / mass
        if capacities[i] >= ceiling:
            break
        mass -= p[i]
        need -= p[i] * capacities[i]
    return order, [min(c, ceiling) for c in capacities]


def decompose(p, order, s):
    """Keep residual target means unnormalized. Use absolute tie times as a check."""
    n = len(order)
    groups = []
    for i in order:
        if not groups or s[groups[-1][0]] != s[i]:
            groups.append([])
        groups[-1].append(i)
    residual = s.copy()
    rho = F(1)
    lottery = {}
    while rho:
        means, centers, original = [], [], []
        mass = 0
        subtotal = F(0)
        for group in groups:
            width = sum(p[i] for i in group)
            center = mass + F(width, 2)
            mu = residual[group[0]]
            a = sum(p[i] * s[i] for i in group) / width
            assert all(residual[i] == mu for i in group)
            assert mu == a - (1-rho) * center
            mass += width
            subtotal += width * mu
            assert subtotal >= rho * mass * mass / 2
            means.append(mu)
            centers.append(center)
            original.append(a)
        assert subtotal == rho * mass * mass / 2
        k = len(groups)
        step = min(((means[j] - means[j-1]) / (centers[j] - centers[j-1])
                    for j in range(1, k)), default=rho)
        event = min(((original[j] - original[j-1]) / (centers[j] - centers[j-1])
                     for j in range(1, k)), default=F(1))
        assert 0 < step <= rho and event == 1-rho+step
        other = tuple(i for group in groups for i in reversed(group))
        for perm in (order, other):
            lottery[perm] = lottery.get(perm, F(0)) + step / 2
        merged = []
        for group, center in zip(groups, centers):
            for i in group:
                residual[i] -= step * center
            if merged and residual[merged[-1][0]] == residual[group[0]]:
                merged[-1].extend(group)
            else:
                merged.append(group)
        groups = merged
        rho -= step
        assert not rho or len(groups) < k
    assert not any(residual) and len(lottery) <= n
    return lottery
