"""Height variation in music stands assembled from interchangeable parts."""

SOURCE = "sum(base[1] * post[1] * desk[1] * (base[3] + post[3] - desk[3]) * (base[3] + post[3] - desk[3]) for base in bases for post in posts for desk in desks)"


def direct(data):
    bases = data["bases"]
    posts = data["posts"]
    desks = data["desks"]
    return sum(base[1] * post[1] * desk[1] * (base[3] + post[3] - desk[3]) * (base[3] + post[3] - desk[3]) for base in bases for post in posts for desk in desks)


def generate(seed, n):
    """Return stock lots at one standard height setting, measured in millimeters."""
    if not 1 <= n <= 8192:
        raise ValueError("unsupported number of stock lots")
    mask = (1 << 64) - 1
    state = (0 if seed is None else seed) & mask

    def choose(width):
        nonlocal state
        state = (state * 2862933555777941757 + 3037000493) & mask
        return (state * width) >> 64

    def lots(nominal, jigs, spread):
        # A jig has a small systematic offset across several short runs.
        bias = tuple(choose(3) - 1 for _ in range(jigs))
        quantities = (1, 2, 3, 4, 4, 6, 8, 8, 12, 12, 16, 24)
        rows = []
        while len(rows) < n:
            jig = choose(jigs)
            run = min(n - len(rows), 1 + choose(5))
            for _ in range(run):
                quantity = quantities[choose(len(quantities))]
                error = bias[jig] + choose(spread + 1) - choose(spread + 1)
                rows.append((jig + 1, quantity, nominal + error, error))
        return tuple(rows)

    return {
        "bases": lots(200, 6, 2),
        "posts": lots(930, 9, 4),
        "desks": lots(130, 5, 2),
    }
