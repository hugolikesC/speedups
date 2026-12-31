"""Two 95-node totals for integer schedules."""


def cases():
    # Quote each print run size in cents. Larger presses have priority
    # where capacities overlap. The two largest charge a setup fee.
    quote = ("*", 32, "x")
    for i in range(22):
        lo = 500 + 8750 * i
        hi = lo + 10500 + 40 * i
        bid = ("*", 28 - i, "x")
        if i >= 20:
            bid = ("+", 250 * i, bid)
        quote = ("if", "<=", 1, -lo - hi, lo * hi, bid, quote)

    # At trigger tick x, choose one earlier picosecond tick per channel.
    # Each channel has one recording gap starting at a whole second.
    channels = []
    for i in range(1, 9):
        seconds = 100 * i
        start = seconds * 10**12
        gap = 250000 + 12500 * i
        frozen = ("*", seconds, ("*", 1000000, 1000000))
        later = ("if", "<", 0, 1, -start - gap, frozen, ("-", "x", gap))
        channels.append(("if", "<=", 0, 1, -start, "x", later))
    while len(channels) > 1:
        channels = [("*", a, b) for a, b in zip(channels[::2], channels[1::2])]
    return (("pressbids", 200000, quote), ("triggers", 10**15, channels[0]))
