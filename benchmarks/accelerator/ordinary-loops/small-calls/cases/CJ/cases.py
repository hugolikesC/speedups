"""Price one panel of every width and height in a sample catalogue.

Each panel costs its area rate plus different trim charges along the two
axes, in cents. Small dimensions can produce more than 384 prices, while
a large rate can apply to just one panel. An empty outer range also skips
construction of the inner range, even if its step would be invalid.
"""


def panels(widths, heights, rate):
    cents = 0
    for x in range(widths):
        for y in range(heights):
            cents += rate * (x + 1) * (y + 1) + 2 * (x + 1) + 5 * (y + 1)
    return cents


def selected(w_start, w_stop, w_step, h_start, h_stop, h_step, *, rate=7):
    cents = 0
    for width in range(w_start, w_stop, w_step):
        for height in range(h_start, h_stop, h_step):
            cents += rate * width * height + 2 * width + 5 * height
    return cents


def by_height(rate, /, *, widths=17, heights=23):
    return sum(
        rate * (x + 1) * (y + 1) + 2 * (x + 1) + 5 * (y + 1)
        for y in range(heights)
        for x in range(widths)
    )


def cases():
    return [
        (panels, (16, 24, 7), {}),
        (panels, (17, 23, 7), {}),
        (panels, (19, 20, 7), {}),
        (panels, (20, 20, 7), {}),
        (panels, (24, 16, 7), {}),
        (panels, (23, 17, 7), {}),
        (panels, (20, 19, 7), {}),
        (panels, (1, 383, 7), {}),
        (panels, (1, 385, 7), {}),
        (panels, (89, 127, 3), {}),
        (panels, (1, 1, 10**12), {}),
        (panels, (0, 512, 7), {}),
        (panels, (385, 0, 7), {}),
        (selected, (16, 0, -1, 24, 0, -1), {}),
        (selected, (17, 0, -1, 1, 24, 1), {"rate": 7}),
        (selected, (20, 0, 1, 1, 24, 0), {}),
        (selected, (20, 0, -1, 1, 24, 0), {}),
        (by_height, (7,), {}),
        (by_height, (7,), {"widths": 16, "heights": 24}),
        (by_height, (7,), {"widths": 0, "heights": 385}),
    ]
