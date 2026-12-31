"""Signed quote margins for colour-matched flower boxes."""


SOURCE = "sum(job[1] * (job[3] - job[2] * flower[2] - flower[3] - box[1] - box[2]) - box[3] for job in orders for flower in flowers if flower[0] == job[0] for box in boxes if box[0] <= flower[1])"


def direct(data):
    orders = data["orders"]
    flowers = data["flowers"]
    boxes = data["boxes"]
    return sum(job[1] * (job[3] - job[2] * flower[2] - flower[3] - box[1] - box[2]) - box[3]
               for job in orders
               for flower in flowers if flower[0] == job[0]
               for box in boxes if box[0] <= flower[1])


def generate(seed, n):
    """Generate paired grower quotes, packaging offers and customer orders."""
    state = (seed * 2654435761) & 0xffffffff

    def pick(limit):
        nonlocal state
        state = (1664525 * state + 1013904223) & 0xffffffff
        return (state * limit) >> 32

    # Popular colour families appear on several seasonal swatch cards.
    palette = (0, 0, 0, 0, 1, 1, 1, 2, 2, 3, 4, 5, 6, 7, 8, 9)
    cards = tuple(palette[pick(len(palette))] for _ in range((n + 1) // 2))
    flowers = []
    boxes = []
    orders = []
    for i in range(n):
        # Growers quote the same hue in pairs. Each supplies a lightness grade.
        petals = 45 + 5 * pick(10)
        flowers.append((cards[i // 2], petals - 20, 36 + pick(81), 150 + pick(301)))

        # Each packaging pair offers one dark finish and one lighter finish.
        shade = 10 + 5 * pick(4) if i % 2 == 0 else 30 + 5 * pick(12)
        boxes.append((shade, 280 + pick(271), 20 + pick(56), 250 + pick(1351)))

        colour = cards[pick(len(cards))]
        quantity = 4 + pick(57)
        stems = 8 + pick(13)
        price = 700 + stems * (60 + pick(65)) + 10 * pick(41)
        orders.append((colour, quantity, stems, price))
    return {"orders": tuple(orders), "flowers": tuple(flowers), "boxes": tuple(boxes)}
