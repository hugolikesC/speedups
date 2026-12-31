"""Audit margins on canvas offers with a fitted frame and contrasting trim."""


SOURCE = "sum(canvas[3] - frame[2] - frame[3] - trim[3] - 2 * (canvas[0] + canvas[1]) * trim[2] for canvas in canvases for frame in frames if frame[0] == canvas[2] for trim in trims if trim[1] != frame[1])"


def direct(data):
    canvases = data["canvases"]
    frames = data["frames"]
    trims = data["trims"]
    return sum(
        canvas[3] - frame[2] - frame[3] - trim[3] - 2 * (canvas[0] + canvas[1]) * trim[2]
        for canvas in canvases
        for frame in frames if frame[0] == canvas[2]
        for trim in trims if trim[1] != frame[1]
    )


def generate(seed, n):
    """Build two catalogues of n items and a rack of up to twelve trims."""
    if not 1 <= n <= 8192:
        raise ValueError("n must be between 1 and 8192")

    # Fixed integer draws keep the price lists reproducible across versions.
    state = (seed * 46337) % 2147483646 + 1

    def draw(limit):
        nonlocal state
        state = (state * 48271) % 2147483647
        return state * limit // 2147483647

    # Each design and frame line comes in a run of standard portrait sizes.
    # The largest print has no stocked frame. Some frames have no matching print.
    print_sizes = ((30, 40), (40, 60), (50, 70), (20, 30), (60, 80), (60, 90), (80, 120))
    frame_sizes = ((30, 40), (20, 30), (40, 50), (40, 60),
                   (50, 70), (60, 80), (60, 90), (80, 100))
    canvases = []
    for i in range(n):
        if i % len(print_sizes) == 0:
            premium = 50 * draw(11)
        width, height = print_sizes[i % len(print_sizes)]
        budget = 900 + 26 * (width + height) + width * height // 5 + premium
        canvases.append((width, height, 1000 * width + height, budget))

    frames = []
    for i in range(n):
        if i % len(frame_sizes) == 0:
            tone = draw(6)
            rate = 8 + draw(10)
            mounting = 450 + 50 * draw(6)
        width, height = frame_sizes[i % len(frame_sizes)]
        cost = 250 + 2 * (width + height) * rate
        frames.append((1000 * width + height, tone, cost, mounting))

    # Two material grades each span the six available colours.
    trims = tuple(
        (i, i % 6, 1 + 2 * (i // 6) + draw(3), 100 + 50 * draw(5))
        for i in range(min(12, n))
    )
    return {"canvases": tuple(canvases), "frames": tuple(frames), "trims": trims}
