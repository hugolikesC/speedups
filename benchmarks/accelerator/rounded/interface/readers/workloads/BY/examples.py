"""Plan a parcel sorting terminal through rising and falling arrival waves."""

from random import Random


def examples(seed):
    draw = Random(seed).randint
    n = draw(8, 36)
    first, gain, capacity = draw(24, 72), draw(1, 5), draw(12, 32)
    peak = first + gain * (n - 1)
    stock = (peak + capacity - 1) // capacity + draw(1, 4)
    target = (first + peak + 2 * capacity - 1) // (2 * capacity)
    rising = dict(n=n, first=first, gain=gain, capacity=capacity)
    falling = dict(n=n, peak=peak, gain=gain, capacity=capacity, target=target)

    # Each wave needs a separate bin for any partial load.
    bins = "((first + gain*x + capacity - 1)//capacity)"
    parcels = "(first + gain*x)"
    # During the decline, use the negative floor of the negative parcel count.
    gap = "(-((gain*x - peak) // capacity) - target)"

    def job(label, body, params):
        return label, f"sum({body} for x in range(n))", params.copy()

    return (
        job("Bins staged", bins, rising),
        job("Parcels outside full bins",
            f"{parcels} - capacity*({parcels}//capacity)", rising),

        # Workers clean each used bin and check the remaining empty stock.
        job("Service seconds",
            f"clean*{bins} + inspect*(stock - {bins})",
            dict(rising, stock=stock, clean=draw(30, 75), inspect=draw(3, 8))),
        # Walk out and back once per bin, starting at the nearest position.
        job("Rack walking distance in centimetres",
            f"{bins} * (2*front + pitch*(((x*gain + capacity + first - 1)"
            " // capacity) - 1))",
            dict(rising, front=draw(100, 300), pitch=draw(45, 90))),

        # Penalize poorly filled waves and late deviations from the staffing plan.
        job("Squared empty slots",
            f"( capacity * {bins} - {parcels} ) ** 2", rising),
        job("Late shift allocation penalty", f"(x + 1) * {gap}**2", falling),

        # Two different bin capacities require distinct rounded lines.
        job("Savings with larger bins",
            f"{bins} - ((first + gain*x + larger - 1)//larger)",
            dict(rising, larger=capacity + draw(3, 8))),
        # Squaring the time weight as well makes the total degree four.
        job("Accelerating late shift penalty", f"(x + 1)**2 * {gap}**2", falling),
    )
