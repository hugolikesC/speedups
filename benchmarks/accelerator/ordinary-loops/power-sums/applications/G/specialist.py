"""Sum a run of cable quotes in microdollars using its constant price step."""


def total(first, stop, spacing, rate, termination):
    # Spacing is positive. A partial final interval includes its left marker.
    if stop <= first:
        return 0
    count = (stop - first + spacing - 1) // spacing

    # Marker k costs base plus k price steps. Across all markers the number
    # of extra steps is 0 + ... + (count - 1) = count * (count - 1) / 2.
    # The product of consecutive integers is even. The same fixed number
    # of integer operations suffices for every count up to 10**13.
    base = first * rate + termination
    step = spacing * rate
    return count * base + count * (count - 1) // 2 * step
