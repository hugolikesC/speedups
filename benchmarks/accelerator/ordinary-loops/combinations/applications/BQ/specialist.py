"""Price interbuilding handoffs using the layout of the mail round.

The pouch visits every desk once before repeating. The successor list
therefore contains each desk ID once, except that the circuit entry
replaces the starting ID. The difference of the two sums recovers the
entry even if the start is already on the circuit.

Each building occupies one contiguous block around the circuit, possibly
split by the entry point. A complete lap crosses one boundary per building
unless all the desks share a building. Whole laps can be removed without
changing the desk from which the remaining handoffs are made.
"""


def total(n, start, links, kinds, fee):
    size = len(links)
    changes = 0
    if n >= size:
        # Building IDs run from zero through the last regular site.
        buildings = max(kinds) + 1
        if buildings == 1:
            return 0
        entry = start + sum(links) - size * (size - 1) // 2
        desk = start
        intake = 0
        while desk != entry:
            desk = links[desk]
            intake += 1

        laps, tail = divmod(n - intake, size - intake)
        changes = laps * buildings
        n = intake + tail

    # This shortened trip is strictly shorter than the desk table.
    desk = start
    for _ in range(n):
        following = links[desk]
        if kinds[desk] != kinds[following]:
            changes += 1
        desk = following
    return changes * fee
