"""Assess side-to-side illumination balance in museum display cases."""

SOURCE = "sum(display[2] * (display[1] + spot[1] + fill[1] * fill[2]) * (display[1] + spot[1] + fill[1] * fill[2]) for display in displays for spot in spots if spot[0] >= display[0] for fill in fills if fill[0] != spot[2])"


def direct(data):
    displays = data["displays"]
    spots = data["spots"]
    fills = data["fills"]
    return sum(
        display[2]
        * (display[1] + spot[1] + fill[1] * fill[2])
        * (display[1] + spot[1] + fill[1] * fill[2])
        for display in displays
        for spot in spots if spot[0] >= display[0]
        for fill in fills if fill[0] != spot[2]
    )


def generate(seed, n):
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("Expected 1 to 8192 displays")
    state = seed & 0xffffffff

    def draw(limit):
        nonlocal state
        state = (1664525 * state + 1013904223) & 0xffffffff
        return (state * limit) >> 32

    # Each table ends with an inventory number. Signed measurements are
    # left-edge illuminance minus right-edge illuminance, in lux.
    displays = []
    for i in range(n):
        width = 40 + 10 * (i % 9)
        ambient = draw(21) - 10
        hours = 7 * (1 + draw(12)) * (6 + draw(5))
        displays.append((width, ambient, hours, i))

    # Right-side spotlights and wide left-side banks use four dimmer channels.
    spots = tuple((60 + 10 * draw(9), -6 - draw(25), i % 4, i)
                  for i in range((n + 1) // 2))
    fills = tuple(((i + 1) % 4, 2 + draw(13), 1 + draw(3), i)
                  for i in range((n + 2) // 3))
    return {"displays": tuple(displays), "spots": spots, "fills": fills}
