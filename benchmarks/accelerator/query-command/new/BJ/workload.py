"""Mount strip needed for stamp album supplements through 2025."""

SOURCE = "sum(order[2] * issue[2] * (issue[3] + 2 * order[3]) for order in orders for issue in issues if issue[1] > order[1])"


def direct(data):
    orders = data["orders"]
    issues = data["issues"]
    return sum(
        order[2] * issue[2] * (issue[3] + 2 * order[3])
        for order in orders
        for issue in issues
        if issue[1] > order[1]
    )


def generate(seed, n):
    if not 1 <= n <= 8192:
        raise ValueError("expected 1 to 8192 rows per table")

    state = seed & 4294967295

    def draw(bound):
        nonlocal state
        state = (1664525 * state + 1013904223) & 4294967295
        return (state * bound) >> 32

    # Later editions account for more of the club's orders.
    editions = (1940, 1950, 1960, 1970, 1980, 1990, 1995, 2000,
                2005, 2010, 2010, 2015, 2015, 2020, 2020, 2020)
    sizes = (1, 1, 1, 2, 2, 3, 4, 6)
    widths = (19, 21, 22, 24, 26, 28, 30, 32, 35, 38, 41, 45, 50)
    orders = []
    issues = []
    for i in range(n):
        cutoff = editions[draw(len(editions))]
        copies = 1 if draw(5) else 2 + draw(5)
        margin = 1 + draw(3)
        orders.append((i + 1, cutoff, copies, margin))

        # Sample one recent issue in ten, with older issues from two eras.
        if i % 10 == 0:
            year = 2021 + draw(5)
        elif draw(3):
            year = 1971 + draw(50)
        else:
            year = 1926 + draw(45)
        designs = sizes[draw(len(sizes))]
        width = widths[draw(len(widths))]
        issues.append((i + 1, year, designs, width))

    return {"orders": tuple(orders), "issues": tuple(issues)}
