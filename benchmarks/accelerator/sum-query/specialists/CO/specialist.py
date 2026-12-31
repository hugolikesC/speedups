"""Exact total margin for fitted frames with a contrasting trim."""


def solve(data):
    canvases = data["canvases"]
    frames = data["frames"]
    trims = data["trims"]
    if not canvases or not frames or not trims:
        return 0

    # A single frame has only one size and one excluded colour to check.
    if len(frames) == 1:
        key, excluded, price, mounting = frames[0]
        count = rates = fees = 0
        for _, colour, rate, fee in trims:
            if colour != excluded:
                count += 1
                rates += rate
                fees += fee
        if not count:
            return 0
        rates *= 2
        cost = (price + mounting) * count + fees
        total = 0
        for width, height, size, budget in canvases:
            if size == key:
                total += budget * count - (width + height) * rates - cost
        return total

    # A colour absent from the frames need only enter the overall totals.
    wanted = {row[1] for row in frames} if len(trims) > 2 * len(frames) else None
    offers = {}
    lookup = offers.get
    rates = fees = 0
    for _, colour, rate, fee in trims:
        rates += rate
        fees += fee
        if wanted is None or colour in wanted:
            n, r, f = lookup(colour, (0, 0, 0))
            offers[colour] = n + 1, r + rate, f + fee

    # Replace each excluded set by its complement. Double rates here so each
    # canvas needs only its width plus height in the subsequent calculation.
    count = len(trims)
    rates *= 2
    unrestricted = count, rates, fees
    for colour, (n, r, f) in offers.items():
        offers[colour] = count - n, rates - 2 * r, fees - f

    sizes = {}
    find = sizes.get
    total = 0
    if len(frames) < len(canvases):
        # Each frame and its eligible trims give three coefficients for any
        # fitting canvas. Combine those coefficients before reading canvases.
        for key, colour, price, mounting in frames:
            n, r, f = lookup(colour, unrestricted)
            if n:
                copies, rate, cost = find(key, (0, 0, 0))
                sizes[key] = copies + n, rate + r, cost + f + (price + mounting) * n
        if not sizes:
            return 0
        for width, height, key, budget in canvases:
            entry = find(key)
            if entry is not None:
                copies, rate, cost = entry
                total += copies * budget - rate * (width + height) - cost
        return total

    # Summarise canvases instead, carrying multiplicity even for zero budgets.
    for width, height, key, budget in canvases:
        copies, money, span = find(key, (0, 0, 0))
        sizes[key] = copies + 1, money + budget, span + width + height

    # Bound setup by one coefficient pair per four frames. These local
    # tables reduce each matching frame to a single multiplication.
    if len(sizes) * (len(offers) + 1) <= len(frames) // 4:
        for key, (copies, money, span) in sizes.items():
            fallback = money * count - span * rates - copies * fees, copies * count
            by_colour = {
                colour: (money * n - span * r - copies * f, copies * n)
                for colour, (n, r, f) in offers.items()
            }
            sizes[key] = fallback, by_colour
        for key, colour, price, mounting in frames:
            entry = find(key)
            if entry is not None:
                fallback, by_colour = entry
                amount, multiplier = by_colour.get(colour, fallback)
                total += amount - multiplier * (price + mounting)
        return total

    for key, colour, price, mounting in frames:
        entry = find(key)
        if entry is not None:
            copies, money, span = entry
            n, r, f = lookup(colour, unrestricted)
            total += n * (money - copies * (price + mounting)) - span * r - copies * f
    return total
