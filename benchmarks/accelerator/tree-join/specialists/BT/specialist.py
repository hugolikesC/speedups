"""Exact arena totals for the five-table replay schema."""


def solve(tables, edges, group):
    if not all(tables):
        return ()
    sessions, phases, cpu, gpu, pacing = tables

    # A phase ID needs one pair of totals for each processor. Only parent
    # keys get storage. Fill this directory before adding any observations.
    processors = {phase: [0, 0, 0, 0] for _, _, phase, _ in phases}
    lookup = processors.get
    for band, phase, _, _ in cpu:
        slot = lookup(phase)
        if slot is not None:
            slot[0] += 1
            slot[1] += band
    for band, _, _, phase in gpu:
        slot = lookup(phase)
        if slot is not None:
            slot[2] += 1
            slot[3] += band

    # Preserve every phase occurrence, even across repeated session IDs.
    runs = {session: [0, 0, 0, 0] for _, session, _, _ in sessions}
    lookup = runs.get
    for weight, _, phase, session in phases:
        slot = lookup(session)
        if slot is not None:
            nc, sc, ng, sg = processors[phase]
            slot[0] += nc * ng
            slot[1] += weight * sc * sg
    del processors

    for weight, session, _, _ in pacing:
        slot = lookup(session)
        if slot is not None:
            slot[2] += 1
            slot[3] += weight

    totals = {}
    for weight, session, _, arena in sessions:
        pairs, score, windows, flags = runs[session]
        if pairs and windows:
            count = pairs * windows
            summed = weight * score * flags
            entry = totals.get(arena)
            if entry is None:
                totals[arena] = [count, summed]
            else:
                entry[0] += count
                entry[1] += summed
    return tuple((arena, *totals[arena]) for arena in sorted(totals))
