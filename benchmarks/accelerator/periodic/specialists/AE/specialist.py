"""Exact pallet shuttle totals in a fixed number of integer operations."""


def advance(state, schedule, ticks):
    if not ticks:
        return state

    x, y, z, mass, bridge, trolley, hoist, delivered = state
    trips, tail = divmod(ticks, 8)
    returning = tail >= 4
    deliveries = trips + returning

    # Every completed crossing, in either direction, covers the same
    # absolute distances. Only the first one carries the incoming mass.
    if deliveries:
        frame = schedule[3][3][-1]
        loaded = schedule[7][3][-1]
        outbound = mass + (deliveries - 1) * loaded
        delivered += outbound - deliveries * frame
        crossed = outbound + trips * frame
        mass = frame if returning else loaded
    else:
        crossed = 0

    bridge_mass = trolley_mass = crossed
    rise = schedule[0][2][-1]
    drop = schedule[4][2][-1]
    hoist += crossed * (rise + drop)
    if tail:
        # A partial crossing reaches the bridge on move two and trolley
        # on move three. The two crossings climb from opposite ends.
        part = tail % 4
        if part:
            z += rise
            hoist += mass * (drop if returning else rise)
            if part >= 2:
                bridge_mass += mass
                if part == 3:
                    trolley_mass = bridge_mass
        else:
            z += rise - drop
        if 2 <= tail < 6:
            x += schedule[1][0][-1]
        if 3 <= tail < 7:
            y += schedule[2][1][-1]

    # Meter coefficients already hold absolute distances.
    bridge += schedule[1][4][3] * bridge_mass
    trolley += schedule[2][5][3] * trolley_mass
    return x, y, z, mass, bridge, trolley, hoist, delivered
