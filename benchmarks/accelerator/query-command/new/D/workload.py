"""Ticket totals for mystery bundles at an arcade prize counter."""

SOURCE = "sum((sticker[1] - sticker[2]) * (charm[1] - charm[2]) * (sticker[3] + charm[3] - 10) for sticker in sticker_bins for charm in charm_bins)"


def direct(data):
    sticker_bins = data["sticker_bins"]
    charm_bins = data["charm_bins"]
    return sum((sticker[1] - sticker[2]) * (charm[1] - charm[2]) * (sticker[3] + charm[3] - 10)
               for sticker in sticker_bins for charm in charm_bins)


def generate(seed, n):
    # Specify the integer stream exactly, independent of library RNG versions.
    state = seed & 0xffffffff

    def draw(size):
        nonlocal state
        state = (1664525 * state + 1013904223) & 0xffffffff
        return (state * size) >> 32

    def bins(base, catalog_limit, capacity, rates):
        styles = min(catalog_limit, (3 * n + 3) // 4)
        prices = tuple(rates[draw(len(rates))] for _ in range(styles))
        popular = max(1, styles // 5)
        rows = []
        for i in range(n):
            # Give each style a facing, with more bins for popular designs.
            style = i if i < styles else draw(popular if draw(2) else styles)
            available = draw(capacity + 1)
            if i < 2:
                available = max(available, 1)
            held = draw(1 + min(4, capacity - available)) if draw(3) == 0 else 0
            rows.append((base + style, available + held, held, prices[style]))
        return tuple(rows)

    return {
        "sticker_bins": bins(1000, 192, 60, (15, 20, 25, 30, 40)),
        "charm_bins": bins(5000, 128, 30, (35, 45, 55, 65, 80, 100)),
    }
