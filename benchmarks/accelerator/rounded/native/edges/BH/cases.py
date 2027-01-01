"""Long quotient chains in rounded planning totals."""


def cases():
    fib = [0, 1]
    for _ in range(72):
        fib.append(fib[-1] + fib[-2])

    limit = 10**15
    k = 10**6
    mixed = (k, -k, k, k, -k, -k, -k, k, -k, k)
    quadratic = (0, k, -k, 0, -k, k, 0, 0, 0, 0)
    jobs = []
    for i, j in ((72, 73), (73, 72), (71, 72), (72, 71), (70, 71)):
        a, d = fib[i], fib[j]
        # Put the final numerator exactly on a multiple of d and just below.
        b = (-a * (limit - 1)) % d
        jobs.append((limit, a, b, d, mixed))
        jobs.append((limit, a, b - 1, d, mixed))
        jobs.append((limit - 1, -a, -limit, d, quadratic))

        # For the negative slopes, y² ± xy nearly cancels x². Start one
        # unit below the next whole level and include a full period.
        cross = k if a > d else -k
        cubic = (0, 0, 0, 0, 0, 0, -k, cross, k, 0)
        jobs.append((d + 1, -a, d - 1, d, cubic))

    # Straddle both the length and intercept cutoffs for scalar counting.
    unit = (0, 0, -k, 0, 0, 0, 0, 0, 0, 0)
    size, offset = 2**20, 2**39
    jobs.extend((
        (size, fib[30], -offset, fib[29], unit),
        (size + 1, fib[30], -offset, fib[29], unit),
        (size, -fib[29], offset, fib[30], unit),
        (size, -fib[29], offset + 1, fib[30], unit),
    ))
    return tuple(jobs)
