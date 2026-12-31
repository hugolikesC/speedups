"""Repeated row fields in ordinary integer summations."""


def cases():
    readings = ((1, 2, -7, 0), (1, 2, 7, 0), (1, 2, -7, 0),
                (1, 2, 7, 0), (3, 0, 0, 1))
    yield (
        "squares",
        "sum(sample[2] * sample[2] for sample in readings)",
        {"readings": readings},
        sum(sample[2] * sample[2] for sample in readings),
    )

    runs = ((7, 2, -3, 2), (8, 0, 3, -2), (9, 1, 2, 3), (9, 1, 2, 3))
    yield (
        "weighted",
        "sum(run[2] * run[2] * run[2] * run[3] for run in runs)",
        {"runs": runs},
        sum(run[2] * run[2] * run[2] * run[3] for run in runs),
    )

    points = ((-2, 9, 4, 1), (-2, 9, 4, 1), (3, 1, 2, 0), (1, 0, 1, 8), (0, 0, 0, 0))
    levels = ((4, 3, 0, 1), (5, -2, 1, 2), (1, 3, 4, 0), (6, -2, 1, 2), (2, 0, 0, 1))
    yield (
        "matched",
        "sum(point[0] * point[0] * level[1] * level[1] for point in points for level in levels if level[1] == point[0])",
        {"points": points, "levels": levels},
        sum(point[0] * point[0] * level[1] * level[1]
            for point in points for level in levels if level[1] == point[0]),
    )

    offsets = ((1, 0, -3, 8), (2, 1, -1, 7), (3, 1, 2, 0))
    signals = ((0, 1, -2, 5), (0, 1, -1, 3), (0, 1, 2, 6), (0, 1, 3, 4))
    yield (
        "interleaved",
        "sum(delta[2] * tone[2] * delta[2] * tone[2] * tone[2] for delta in offsets for tone in signals if delta[2] < tone[2])",
        {"offsets": offsets, "signals": signals},
        sum(delta[2] * tone[2] * delta[2] * tone[2] * tone[2]
            for delta in offsets for tone in signals if delta[2] < tone[2]),
    )

    targets = ((3, 3, 0, 0), (1, -1, 0, 0))
    probes = ((2, -1, 0, 0), (1, 1, 0, 0), (3, 2, 0, 0))
    yield (
        "sixth",
        "sum((a[1]-b[1]) * (a[1]-b[1]) * (a[1]-b[1]) * (a[1]-b[1]) * (a[1]-b[1]) * (a[1]-b[1]) for a in targets for b in probes if b[0] >= a[0])",
        {"targets": targets, "probes": probes},
        sum((a[1] - b[1]) * (a[1] - b[1]) * (a[1] - b[1]) * (a[1] - b[1])
            * (a[1] - b[1]) * (a[1] - b[1])
            for a in targets for b in probes if b[0] >= a[0]),
    )

    entries = ((0, -2, 1, 0), (1, 3, 1, 1))
    batches = ((0, 1, 2, 9), (1, 1, 1, 0), (1, 1, 1, 0))
    flags = ((8, 1, 0, 0), (2, 2, 1, 1), (3, 2, 1, 5))
    tickets = ((0, 1, 2, 3), (0, 1, 2, 3))
    yield (
        "copies",
        "sum(entry[1] * entry[1] * entry[1] * entry[1] for entry in entries for batch in batches if entry[0] != batch[0] for flag in flags if flag[1] <= batch[2] for ticket in tickets)",
        {"entries": entries, "batches": batches, "flags": flags, "tickets": tickets},
        sum(entry[1] * entry[1] * entry[1] * entry[1]
            for entry in entries for batch in batches if entry[0] != batch[0]
            for flag in flags if flag[1] <= batch[2] for ticket in tickets),
    )

    sensors = ((0, 0, 0, 1000000), (1, 0, 0, -1000000), (2, 0, 0, -1),
               (3, 0, 0, 3), (4, 0, 0, 9))
    cutoffs = ((4, 2, 0, 0),)
    yield (
        "residue",
        "sum((v[3]*v[3]) * (v[3]*v[3]) + v[3]*v[3] - v[3]*(v[3]*(v[3]*v[3])) for v in sensors for guard in cutoffs if guard[0] > v[0])",
        {"sensors": sensors, "cutoffs": cutoffs},
        sum((v[3] * v[3]) * (v[3] * v[3]) + v[3] * v[3] - v[3] * (v[3] * (v[3] * v[3]))
            for v in sensors for guard in cutoffs if guard[0] > v[0]),
    )

    amplitudes = ((-1000000, 1, 2, 3), (2, 1, 3, 2), (-2, 1, 0, 0))
    yield (
        "thirtytwo",
        "sum((x[0]*x[0]*x[0]*x[0]*x[0]*x[0]*x[0] * x[0]*x[0]*x[0]*x[0]*x[0]*x[0]*x[0]) * ((x[0]*x[0]*x[0]*x[0]*x[0]*x[0]*x[0] * x[0]*x[0]*x[0]*x[0]*x[0]*x[0]*x[0]) * (x[0]*x[0]*x[0]*x[0])) for x in amplitudes)",
        {"amplitudes": amplitudes},
        sum((x[0]*x[0]*x[0]*x[0]*x[0]*x[0]*x[0] * x[0]*x[0]*x[0]*x[0]*x[0]*x[0]*x[0])
            * ((x[0]*x[0]*x[0]*x[0]*x[0]*x[0]*x[0] * x[0]*x[0]*x[0]*x[0]*x[0]*x[0]*x[0])
               * (x[0]*x[0]*x[0]*x[0])) for x in amplitudes),
    )
