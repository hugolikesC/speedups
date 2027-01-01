"""Sum the rising workshop rent and the flat tail in constant work."""


def total(n, area, initial, increase, standard, service):
    # The increase is positive. The last index priced at or below the cap
    # may tie it exactly, in which case the progression still gives that rate.
    last = (standard - initial) // increase
    months = min(n, last + 1)

    # Pair the first and last rates. An empty lease has no pairs or tail.
    rising = months * (2 * initial + (months - 1) * increase) // 2
    flat = (n - months) * standard
    return area * (rising + flat) + n * service
