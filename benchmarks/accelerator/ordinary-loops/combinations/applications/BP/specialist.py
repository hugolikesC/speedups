"""Inspect at most one outgoing shore transition per survey marker.

The approach and one circuit visit each marker exactly once. The list
of successors therefore contains every ID except the start, plus the
circuit entry. Subtracting the sum of all IDs recovers that entry even
when the boat starts on the circuit. Only the circuit repeats.
"""


def total(n, start, links, kinds, seconds):
    marker = start
    length = len(links)
    clips = 0
    laps = 0

    if n > length:
        entry = sum(links) + start - length * (length - 1) // 2
        # Count the leg that enters the circuit as part of the approach.
        for approach in range(length):
            if marker == entry:
                break
            target = links[marker]
            clips += kinds[marker] != kinds[target]
            marker = target
        else:
            raise ValueError("The route does not reach the circuit entry")
        length -= approach
        laps, n = divmod(n - approach, length)

    # Walk the requested prefix, or the leftover part of the circuit.
    prefix = 0
    for _ in range(n):
        target = links[marker]
        prefix += kinds[marker] != kinds[target]
        marker = target
    clips += prefix

    if laps:
        # Reuse that prefix and finish one lap, including its closing edge.
        per_lap = prefix
        for _ in range(length - n):
            target = links[marker]
            per_lap += kinds[marker] != kinds[target]
            marker = target
        clips += laps * per_lap
    return clips * seconds
