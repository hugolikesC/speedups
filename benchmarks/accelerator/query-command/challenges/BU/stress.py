"""Signed package volumes in opening stock reports."""

SOURCE = "sum((posting[1] * pack[1] * pack[2] * pack[3] + posting[2]) * sample[1] * report[1] for posting in postings for pack in packs if pack[0] == posting[0] for sample in samples if posting[3] < sample[0] for report in reports if sample[0] <= report[0])"


def _case(label, postings, packs, samples, reports, expected):
    data = {
        "postings": postings,
        "packs": packs,
        "samples": samples,
        "reports": reports,
    }
    return label, SOURCE, data, expected


def cases():
    # A cube of side 65536 has volume 2**48. Moving 32768 units
    # therefore changes the volume by exactly 2**63 before corrections.
    edge = 2**63
    return (
        _case(
            "minimum at negative key",
            ((-1000000, -32768, 0, -1), (-999999, 1000000, 17, -1)),
            ((1000000, 1000000, 1000000, 1000000), (-1000000, 65536, 65536, 65536)),
            ((-1, 1000000, 1, 0), (0, 1, 2, 0), (1, 1000000, 3, 0)),
            ((0, 1, 9, 0),),
            -edge,
        ),
        _case(
            "maximum after correction",
            ((1000000, 32768, -1, 999999),),
            ((1000000, 65536, 65536, 65536), (-1000000, 1, 1, 1)),
            ((1000000, 1, 4, 0), (999999, 1000000, 5, 0)),
            ((1000000, 1, 1, 0),),
            edge - 1,
        ),
        _case(
            "negated minimum",
            ((0, -32768, 0, -5),),
            ((0, 65536, 65536, 65536),),
            ((-4, 1, 7, 0),),
            ((-4, -1, 2, 0),),
            edge,
        ),
        # The second item supplies only a volume correction. Both items
        # fit separately, but together their sum falls below the minimum.
        _case(
            "one below minimum",
            ((-1, -32768, 0, 2), (1, 0, -1, 2)),
            ((1, 2, 3, 4), (-1, 65536, 65536, 65536)),
            ((3, 1, 0, 0),),
            ((3, 1, 1, 0),),
            -edge - 1,
        ),
        # Equal volumes with opposite quantities cancel. The corrections
        # leave one unit per copy even though individual terms exceed 10**29.
        _case(
            "residue across keys",
            ((-8, 1000000, 37, -1), (8, -1000000, -36, -1)),
            ((8, 1000000, 1000000, 1000000), (-8, 1000000, 1000000, 1000000)),
            ((0, 1000000, 3, 0),),
            ((0, 1, 9, 0),),
            1000000,
        ),
        # Reports cancel at day -4. Day zero precedes the reversal at
        # that day's close. By day one the two quantities cancel.
        _case(
            "reversal on sample day",
            ((17, -1000000, 0, -5), (17, 1000000, 0, 0)),
            ((17, 1000000, 1000000, 1000000),),
            ((1, 1000000, 1, 0), (-5, 1000000, 2, 0), (0, 3, 3, 0), (-4, 1, 4, 0)),
            ((1, 1, 8, 0), (-4, -1, 7, 0)),
            -3 * 10**24,
        ),
        # Each paired item leaves 10**18 from a one-unit side difference.
        # Each of the two day-zero samples appears under both cutoffs.
        _case(
            "repeated signed batches",
            ((-7, 1000000, 1, -1),) * 128 + ((7, -1000000, -1, -1),) * 128,
            ((-7, 1000000, 1000000, 1000000),) * 8 + ((7, 1000000, 1000000, 999999),) * 8,
            ((0, 1, 3, 0), (1, 1000000, 5, 0), (0, 1, 3, 0)),
            ((0, 1, 4, 0), (1, 1, 5, 0)),
            128 * 8 * 10**18 * (1000000 + 4),
        ),
        _case(
            "empty report list",
            ((-1000000, 1000000, 1000000, -1000000),),
            ((-1000000, 1000000, 1000000, 1000000),),
            ((0, 1000000, 6, 0),),
            (),
            0,
        ),
    )
