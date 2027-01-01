"""What is the best puzzle streak and total score when each success earns the current streak length?"""


def solve(seed, n):
    stream = seed
    chance = 47 + seed % 43
    streak = 0
    best = 0
    points = 0
    for i in range(n):
        stream = (1664525 * stream + 1013904223) % 4294967296
        if stream // 256 % 100 < chance:
            streak += 1
            points += streak
            if streak > best:
                best = streak
        else:
            streak = 0
    return best, points


def control(seed, n):
    chance = 47 + seed % 43
    stream = seed
    start = longest = points = 0
    for k in range(n):
        stream = (1664525 * stream + 1013904223) % 4294967296
        if stream // 256 % 100 >= chance:
            run = k - start
            points += run * (run + 1) // 2
            if run > longest:
                longest = run
            start = k + 1
    run = n - start
    return max(run, longest), points + run * (run + 1) // 2
