"""Cut area in square millimetres for fitted display counter liners."""

SOURCE = "sum(counter[1] * (zone[2] - zone[1]) * (counter[2] - counter[3] - zone[3]) for counter in counters for zone in zones if zone[0] == counter[0])"


def generate(seed, n):
    state = seed

    def draw(limit):
        nonlocal state
        state = (1103515245 * state + 12345) & 2147483647
        return (state * limit) >> 31

    zones = []
    designs = []
    while len(zones) < n:
        design = 1000 + 7 * len(designs)
        designs.append(design)
        left_over = n - len(zones)
        count = min(left_over, 2 + draw(6))
        if left_over == count + 1:
            count += 1

        # Vary the divider positions around a nominal equal-width layout.
        # Leave six millimetres between adjacent pieces for the divider.
        width = 900 + 150 * draw(9)
        left = 0
        for i in range(1, count + 1):
            right = width * i // count
            if i < count:
                right += 5 * (draw(9) - 4)
            setback = 10 + 5 * draw(9)
            zones.append((design, left, right, setback))
            left = right + 6

    # Every design has an initial order. Repeat buyers often use a small
    # standard range, with the remaining orders drawn from the full catalog.
    standard = max(1, len(designs) // 8)
    counters = []
    for i in range(n):
        if i < len(designs):
            design = designs[i]
        else:
            pool = standard if draw(5) < 2 else len(designs)
            design = designs[draw(pool)]
        copies = (1, 1, 1, 2, 2, 3, 4, 6)[draw(8)]
        depth = 450 + 25 * draw(15)
        rear = 20 + 5 * draw(15)
        counters.append((design, copies, depth, rear))
    return {"counters": tuple(counters), "zones": tuple(zones)}


def direct(data):
    counters = data["counters"]
    zones = data["zones"]
    return sum(counter[1] * (zone[2] - zone[1]) * (counter[2] - counter[3] - zone[3])
               for counter in counters for zone in zones if zone[0] == counter[0])
