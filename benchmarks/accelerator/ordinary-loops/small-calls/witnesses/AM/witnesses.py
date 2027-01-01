"""Sum the Manhattan distances from the top left pixel of a long image strip.

The rate is the pixel pitch in micrometres along either axis. Only the
strip width and sometimes the rate are supplied. The default line count
makes the grid large even when the strip is a single pixel wide.
"""


def total_distance(width, rate=4, height=1_000_000_000):
    distance = 0
    for column in range(width):
        for row in range(height):
            distance += rate * (column + row)
    return distance


def witnesses():
    height = 1_000_000_000
    calls = (
        ((1,), {}),
        ((2, 1), {}),
        ((), {"width": 7}),
        ((25,), {"rate": 9}),
        ((100,), {}),
        ((101, 7), {}),
        ((), {"rate": 2, "width": 127}),
    )
    rows = []
    for args, kwargs in calls:
        width = args[0] if args else kwargs["width"]
        rate = args[1] if len(args) == 2 else kwargs.get("rate", 4)
        # Rotating the strip by 180 degrees pairs each pixel with one
        # whose distance completes a path to the opposite corner.
        # Summing both distances over the grid counts each pixel twice.
        corner_steps = (width - 1) + (height - 1)
        expected = width * height * corner_steps * rate // 2
        rows.append((total_distance, args, kwargs, expected))
    return rows
