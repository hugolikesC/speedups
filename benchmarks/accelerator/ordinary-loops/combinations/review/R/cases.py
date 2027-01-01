"""Check cancellation, higher powers and final adjustments in running charges."""


def balanced(n, x, y, z, step):
    total = 17
    bias = x - y
    for t in range(n):
        pair = x + y
        cross = pair ** 3 - x ** 3 - y ** 3
        total += cross - 3 * x * y * pair + z + t * step - bias
        x += 2
        y -= 3
        z -= step
    return total


def ledger(n, a, b, c, d, weight, step):
    total = 11
    anchor = c + d
    for t in range(n):
        base = (a - b) * (c + d) ** 2
        total -= weight * base - (anchor - 2)
        a += step
        b -= 2
        c -= 1
        d += 3
    return total


def fourth(n, x, y, z, weight):
    total = 3
    for t in range(n):
        total += weight * x * y * z * (t - 3) + 2
        x += 1
        y += 1
        z += 1
    return total


def sixth(n, x, y, z):
    total = 0
    for t in range(n):
        first = x * y * z
        second = (x - 3) * (y - 3) * (z - 3)
        total += first * second
        x += 1
        y += 1
        z += 1
    return total


def square_difference(n, x, y, z, scale):
    total = 0
    for t in range(n):
        product = x * y
        total += (product + z) ** 2 - scale * (product - z) ** 2
        x -= 2
        y += 1
        z += 3
    return total


def square_total(n, p, q, r):
    total = 0
    for t in range(n):
        total += (p + q) * r
        p -= 2
        q += 1
        r += 3
    return total * total + 1


def settlement(n, x, y, z, target, fee):
    total = 5
    for t in range(n):
        total += x * (y - z) ** 2
        x += 1
        y -= 1
        z += 2
    return (total - target) ** 2 // (total + fee)


def cases():
    return (
        (balanced, (500, -8, 7, -15, 3), {}),
        (balanced, (397, 7, 1, 3), {"step": -2}),
        (balanced, (403, 9, -5, 14, 0), {}),
        (balanced, (390, 2.1, 0.3, 7, 1), {}),
        (ledger, (411, -5, 3, 1, 4, -3, 1), {}),
        (ledger, (405, 7, 7, 8, -6, 9, -2), {}),
        (ledger, (408, 2, 1, 5, 3, 0, -3), {}),
        (ledger, (389, 3, 4, 1, 1, 0, None), {}),
        # The first four or six products vanish, even with a nonzero leading term.
        (fourth, (500, 0, -1, -2, -1), {}),
        (fourth, (500, 0, -1, -2, 0), {}),
        (fourth, (5, 0, -1, -2, 1), {}),
        (sixth, (7, 0, -1, -2), {}),
        (sixth, (407, 0, -1, -2), {}),
        (square_difference, (512, 7, -4, 1, 1), {}),
        (square_difference, (512, 7, -4, 1, -1), {}),
        (square_total, (433, 2, -2, 5), {}),
        (square_total, (1, 6, -3, -2), {}),
        # The signed cubic sums to zero over the symmetric 401 positions.
        (settlement, (401, -200, 600, 0, 3, -5), {}),
        (settlement, (400, -200, 600, 0, 3, -5), {}),
        (settlement, (401, -200, 600, 0, 9, 2), {}),
        (settlement, (0, 2, 3, 4, 1, -8), {}),
    )
