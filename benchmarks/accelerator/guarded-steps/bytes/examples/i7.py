"""How many rising edges does a two-threshold switch detect and does it finish on?"""


def solve(data, seed):
    low = 8 + seed % 208
    high = low + 16
    on = 0
    edges = 0
    for x in data:
        if on == 0 and x >= high:
            edges += 1
            on = 1
        elif on == 1 and x <= low:
            on = 0
    return edges, on


def control(data, seed):
    low = 8 + seed % 208
    # Samples strictly between the thresholds never change the switch.
    levels = bytes(low + 1) + b"\x01" * (255 - low)
    events = data.translate(levels, bytes(range(low + 1, low + 16)))
    rising = events.count(b"\x00\x01") + events.startswith(b"\x01")
    return rising, int(events.endswith(b"\x01"))
