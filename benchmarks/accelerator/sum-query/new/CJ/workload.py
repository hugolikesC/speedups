"""Public bench places in a festival seating plan."""

SOURCE = "sum((plot[2] - plot[3]) * band[2] * (span[1] - span[3]) * bench[2] for plot in plots for band in bands if band[0] == plot[1] for span in spans if band[1] == span[0] for bench in benches if bench[0] == span[2])"


def direct(data):
    plots = data["plots"]
    bands = data["bands"]
    spans = data["spans"]
    benches = data["benches"]
    return sum(
        (plot[2] - plot[3]) * band[2] * (span[1] - span[3]) * bench[2]
        for plot in plots
        for band in bands if band[0] == plot[1]
        for span in spans if band[1] == span[0]
        for bench in benches if bench[0] == span[2]
    )


def generate(seed, n):
    """Build plots from reusable block layouts, row plans and bench models."""
    if not 1 <= n <= 8192:
        raise ValueError("expected between 1 and 8192 plots")

    state = seed % 2147483646 + 1

    def draw(bound):
        nonlocal state
        state = state * 48271 % 2147483647
        return state % bound

    layout_count = (n + 4) // 5
    row_count = (n + 3) // 4
    models = min(n, 6)

    # Model ID, seating length in cm, marked places, pitch in cm.
    benches = []
    for number in range(models):
        places = 3 + number % 3
        pitch = 45 + 5 * (number // 3)
        benches.append((100 + number, places * pitch, places, pitch))

    # Each row has spans of bench bays. Some bays stay clear for aisles.
    spans = []
    for number in range(min(n, 2 * row_count)):
        bays = 1 + draw(4)
        gaps = draw(min(bays, 2))
        spans.append((3000 + number % row_count, bays, 100 + draw(models), gaps))

    # Bands repeat one row plan across a part of the block.
    bands = []
    offset = draw(row_count)
    stride = max(1, row_count // 3)
    for number in range(min(n, 3 * layout_count)):
        position, layout = divmod(number, layout_count)
        row = (layout + offset + position * stride) % row_count
        bands.append((200 + layout, 3000 + row, 1 + draw(4), 1 + position))

    # Whole blocks set aside for invited groups are excluded from public stock.
    plots = []
    for number in range(n):
        blocks = 1 + draw(3)
        reserved = 1 if blocks > 1 and draw(4) == 0 else 0
        plots.append((number, 200 + number % layout_count, blocks, reserved))

    return {"plots": tuple(plots), "bands": tuple(bands),
            "spans": tuple(spans), "benches": tuple(benches)}
