"""Signed distance on a feeder and its downstream inspection circuit."""


def total(n, start, onward, metres):
    """Sum contiguous runs up to the first return to the circuit head.

    Every forward link advances one index. A backward link leaving a
    positive pipe joins the main from a feeder. One leaving a negative
    pipe closes the relief sewer and identifies both ends of the circuit.
    Thus at most two runs need scanning, regardless of the step count.
    """
    distance = 0
    while n:
        last = start + n - 1
        end = start
        while end < last and onward[end] > end:
            end += 1

        # The departure at the backward link also contributes its length.
        distance += sum(metres[start:end + 1])
        if end == last:
            break

        n = last - end
        start = onward[end]
        if metres[end] < 0:
            laps, tail = divmod(n, end + 1 - start)
            distance += laps * sum(metres[start:end + 1])
            distance += sum(metres[start:start + tail])
            break
    return distance
