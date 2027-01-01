"""Exact grid totals for constant rules, sparse costs and nearly full boxes."""


def _examples(n, k):
    # n is the side length scale and k is an interior column.
    h = n - 1
    x, y = n - 1, h - 1
    box = ((n, 0, n*x), (-n, 0, 0), (0, n, n*y), (0, -n, 0))
    loose = ((0, 0, 0), (0, 0, n*n), (1, 1, x+y),
             (-1, -1, 0), (1, -1, x), (-1, 1, y))
    # The first 47 rules admit the entire box. The final one asks for
    # 0 <= -1, so it alone rejects all n*h unit contributions.
    contradiction = (
        "Only the final constant rule fails", n, h,
        box + loose*7 + ((0, 0, 1), (0, 0, -1)),
        (1, 0, 0, 0, 0, 0, 0, 0, 0, 0), 0,
    )

    # Each signed linear form has one maximizing corner. Reducing its
    # maximum by one removes just that point, since both slopes are nonzero.
    a, b = n//2 - 1, n//2 + 1
    cuts = ((a, b, a*x + b*y - 1), (-a, b, b*y - 1),
            (a, -b, a*x - 1), (-a, -b, -1), (0, 0, 0))
    # For i=0..x, sum(i²) = (2*x+1)*sum(i)/3. Thus the full sum of
    # i²j - ij² is 2*(x-y)*sum(i)*sum(j)/3. Only the far corner has
    # a nonzero mixed contribution. All four contribute the constant 7.
    sx, sy = n*x//2, h*y//2
    mixed = 2*(x-y)*sx*sy//3 - x*y*(x-y)
    clipped = (
        "Four missing corners on an almost square grid", n, h, cuts,
        (7, 0, 0, 0, 0, 0, 0, 1, -1, 0), 7*(n*h-4) + mixed,
    )

    # The scaled bounds enforce k-1 < i < k+1 and 0 < j < h-1.
    # This leaves h-2 points. The cost 1 + (i-k)*j² is exactly one
    # throughout the column even for the largest j.
    column = (
        "Quadratic coefficient vanishes in the surviving column", n, h,
        ((-n, 0, -n*(k-1)-1), (n, 0, n*(k+1)-1),
         (0, -n, -1), (0, n, n*(h-1)-1)),
        (1, 0, 0, 0, 0, -k, 0, 0, 1, 0), h-2,
    )

    # The last row j=x requires i<=pivot and i>=pivot. Moving down
    # by one row adds n to both slacks, so all earlier rows are full.
    # Their cubes sum to (1+...+(x-1))² per column. Add the lone x³.
    pivot = n//3 + 1
    triangle = x*(x-1)//2
    last = (
        "One point left in the last row", n, n,
        ((1, n, n*x + pivot), (-1, n, n*x - pivot)),
        (0, 0, 0, 0, 0, 0, 0, 0, 0, -10**6),
        -10**6 * (n*triangle*triangle + x**3),
    )
    return contradiction, clipped, column, last


def cases():
    return _examples(10**15, 10**6)
