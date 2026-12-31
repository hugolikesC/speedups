"""Weekly planning inputs for a stereo headphone assembly line."""

from random import Random


def generate(seed, n):
    """Cross observed shift outcomes with kit quotes and sales terms."""
    if not 1 <= n <= 8192:
        raise ValueError("Expected between 1 and 8192 shift records")
    rng = Random(seed)

    def shift():
        crew = rng.randint(5, 9)
        started = crew * rng.randint(20, 38)
        failed = (started * rng.randint(15, 95) + 500) // 1000
        recovered = (failed * rng.randint(45, 90) + 50) // 100
        overhead = crew * 8 * rng.randint(1800, 3000) + rng.randint(15000, 42000)
        return started, failed, recovered, overhead

    def quote():
        # A shared purchasing index moves several items in the same quote.
        index = rng.randint(85, 120)
        driver = 350 * index // 100 + rng.randint(-25, 25)
        board = 690 * index // 100 + rng.randint(-80, 80)
        other = 600 * index // 100 + rng.randint(-40, 40)
        repair = 225 * index // 100 + rng.randint(-30, 30)
        return driver, board, other, repair

    def contract():
        if rng.randrange(2):
            price = rng.randint(3400, 4200)
            fee = price * rng.randint(0, 3) // 100
            freight = rng.randint(40, 95)
        else:
            price = rng.randint(4799, 5999)
            fee = price * rng.randint(10, 25) // 100
            freight = rng.randint(300, 650)
        discount = price * rng.randint(12, 30) // 100
        return price, discount, fee, freight

    tables = (
        tuple(shift() for _ in range(n)),
        tuple(quote() for _ in range((n + 4) // 5)),
        tuple(contract() for _ in range((n + 7) // 8)),
    )
    started, failed, recovered, overhead = (("col", 0, k) for k in range(4))
    driver, board, other, repair = (("col", 1, k) for k in range(4))
    price, discount, fee, freight = (("col", 2, k) for k in range(4))

    shipped = ("+", ("-", started, failed), recovered)
    net = ("-", ("-", price, fee), freight)
    sales = ("-", ("*", shipped, net), ("*", recovered, discount))
    kit = ("+", ("+", ("*", 2, driver), board), other)
    costs = ("+", ("+", ("*", started, kit), ("*", failed, repair)), overhead)
    return tables, ("-", sales, costs)
