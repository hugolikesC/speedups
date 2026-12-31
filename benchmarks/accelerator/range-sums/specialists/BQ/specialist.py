"""Sum all adjacent chapter comparison grids by marking chapters."""


def solve(bounds, expr):
    n = bounds[0][0]
    if n < 2:
        return 0
    _, questions, goals = expr
    a, q = questions[1], questions[2][1]
    b, g = goals[1], goals[2][1]
    # For lengths u and v, sums of 1, u (or v), and uv are respectively
    # C(n+1,3), C(n+2,4), and C(n+3,5). Use a common denominator.
    weight = 20 * a * b + (n + 2) * (5 * (a * g + b * q) + q * g * (n + 3))
    return n * (n * n - 1) * weight // 120
