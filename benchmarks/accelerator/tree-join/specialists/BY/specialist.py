"""Exact catering bid totals for the fixed six-table schema of application R."""


def _anchors(rows, column):
    # Each entry starts with the joined count and total, followed by
    # the count and total of alternatives on this side of the join.
    index = {}
    lookup = index.get
    for row in rows:
        key = row[column]
        entry = lookup(key)
        if entry is None:
            index[key] = [0, 0, 1, row[0]]
        else:
            entry[2] += 1
            entry[3] += row[0]
    return index


def solve(tables, edges, group):
    if not all(tables):
        return ()
    bids, menus, crews, shifts, kits, windows = tables

    # Index just the smaller side. Every match adds all alternatives
    # from that side directly into the vendor's final summary.
    if len(crews) <= len(menus):
        vendors = _anchors(crews, 1)
        other, column = menus, 3
    else:
        vendors = _anchors(menus, 3)
        other, column = crews, 1
    vendor_at = vendors.get
    for row in other:
        entry = vendor_at(row[column])
        if entry is not None:
            entry[0] += entry[2]
            entry[1] += entry[3] * row[0]
    if not any(entry[0] for entry in vendors.values()):
        return ()

    gates = {}
    gate_at = gates.get
    for weight, slot, _, _ in windows:
        gate = gate_at(slot)
        if gate is None:
            gates[slot] = [1, weight]
        else:
            gate[0] += 1
            gate[1] += weight

    # A shift ties its own stall to its own slot. Missing keys contribute
    # nothing, even if a different shift at this stall has appointments.
    stalls = _anchors(kits, 2)
    stall_at = stalls.get
    for weight, slot, stall, _ in shifts:
        entry = stall_at(stall)
        if entry is None:
            continue
        gate = gate_at(slot)
        if gate is not None:
            entry[0] += entry[2] * gate[0]
            entry[1] += entry[3] * gate[1] * weight

    zones = {}
    zone_at = zones.get
    absent = (0, 0)
    for weight, vendor, stall, zone in bids:
        v = vendor_at(vendor, absent)
        s = stall_at(stall, absent)
        count = v[0] * s[0]
        if count:
            total = weight * v[1] * s[1]
            entry = zone_at(zone)
            if entry is None:
                zones[zone] = [count, total]
            else:
                entry[0] += count
                entry[1] += total
    return tuple((zone, tally[0], tally[1]) for zone, tally in sorted(zones.items()))
