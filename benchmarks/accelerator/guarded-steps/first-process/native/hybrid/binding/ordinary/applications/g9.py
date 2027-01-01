"""How accurate is a delivery time estimate that reacts more quickly to delays than early arrivals?"""


def solve(seed, n):
    stream = seed
    estimate = 30 + seed % 31
    late = 0
    total = 0
    for i in range(n):
        stream = (1103515245 * stream + 12345) % 2147483648
        actual = 10 + stream // 4096 % 60
        if i % 12 == 0:
            actual += 50
        gap = actual - estimate
        if gap > 0:
            estimate += (gap + 3) // 4
            late += 1
        else:
            estimate += gap // 8
            gap = 0 - gap
        total += gap
    return estimate, late, total


def control(seed, n):
    stream = seed
    estimate = 30 + seed % 31
    late = total = 0
    for k in range(n):
        stream = (1103515245 * stream + 12345) % 2147483648
        actual = (60 if k % 12 == 0 else 10) + stream // 4096 % 60
        total += abs(actual - estimate)
        if actual > estimate:
            estimate = (3 * estimate + actual + 3) // 4
            late += 1
        else:
            estimate = (7 * estimate + actual) // 8
    return estimate, late, total
