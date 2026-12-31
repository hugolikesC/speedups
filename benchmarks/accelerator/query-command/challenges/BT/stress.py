"""Synthetic analytics totals at signed integer boundaries."""


def cases():
    return (
        (
            "subtotal-limit",
            "sum(chunk[0] * chunk[1] * chunk[2] * 65536 - chunk[3] for chunk in chunks)",
            {"chunks": ((65536, 65536, 16384, 0),) * 2 + ((0, 0, 0, 1),)},
            # Two copies of 2**62 precede a unit debit.
            2**63 - 1,
        ),
        (
            "refund-minimum",
            "sum(batch[0] * batch[1] * batch[2] * batch[3] for batch in batches)",
            {"batches": ((-131072, 65536, 65536, 65536),)
                        + ((32768, 65536, 65536, 65536),) * 3},
            # The refund is four units of 2**63. Three units return.
            -(2**63),
        ),
        (
            "strict-cutoff",
            "sum(event[1] * event[2] * rate[2] * rate[3] for event in events for rate in rates if event[0] < rate[0])",
            {
                "events": ((-1, 32768, 32768, 0),) * 2 + ((0, 65536, 65536, 0),),
                "rates": ((0, 0, 65536, 65536),),
            },
            # The event exactly at the cutoff contributes nothing.
            2**63,
        ),
        (
            "debit-past-minimum",
            "sum(adjustment[1] - adjustment[2] * factor[1] * factor[1] * factor[1] for factor in factors for adjustment in adjustments if adjustment[0] == factor[0])",
            {
                "factors": ((8, 65536, 0, 0), (9, 131072, 0, 0)),
                "adjustments": ((8, -1, 32768, 0), (7, 1, 32768, 0)),
            },
            # Only code 8 matches, giving a debit of 2**(15 + 3*16) plus one.
            -(2**63) - 1,
        ),
        (
            "triples-past-limit",
            "sum(sheet[1] * sheet[2] * sheet[3] * stack[1] * stack[2] * stack[3] * pallet[1] * pallet[2] for sheet in sheets for stack in stacks if sheet[0] == stack[0] for pallet in pallets if pallet[3] > stack[0])",
            {
                "sheets": ((7, 4096, 65536, 65536),) * 2,
                "stacks": ((7, 65536, 65536, 65536),) * 2,
                "pallets": ((1, 65536, 65536, 8), (2, 65536, 65536, 8),
                            (3, 524288, 524288, 7)),
            },
            # Eight triples survive, each worth 2**(12 + 7*16).
            2**127,
        ),
        (
            "negative-wide-product",
            "sum(-65536 * layout[0] * layout[0] * layout[1] * layout[1] * layout[2] * layout[2] * layout[3] - 1 for layout in layouts)",
            {"layouts": ((65536, 65536, 65536, 65536),)},
            # Eight factors of magnitude 2**16, followed by a unit debit.
            -(2**128) - 1,
        ),
        (
            "calibration-residue",
            "sum((reading[1] * gain[1] * 65536 * 65536 - reading[2]) * (reading[1] * gain[1] * 65536 * 65536 + reading[2]) - reading[1] * gain[1] * 65536 * 65536 * reading[1] * gain[1] * 65536 * 65536 for reading in readings for gain in gains if gain[0] != reading[0])",
            {
                "readings": ((7, 65536, 3, 0), (9, -65536, 5, 0)),
                "gains": ((7, 65536, 0, 0), (8, -65536, 0, 0), (9, 65536, 0, 0)),
            },
            # (t-r)(t+r)-t*t = -r*r. Each reading matches two other gains.
            -2 * (3**2 + 5**2),
        ),
        (
            "missing-permits",
            "sum(layer[0] * sample[0] * frame[0] * track[0] * channel[0] * page[0] * volume[0] * permit[0] for layer in layers for sample in samples for frame in frames for track in tracks for channel in channels for page in pages for volume in volumes for permit in permits if permit[1] == volume[1])",
            {
                "layers": ((524288, 0, 0, 0),) * 2,
                "samples": ((524288, 0, 0, 0),) * 2,
                "frames": ((524288, 0, 0, 0),) * 2,
                "tracks": ((524288, 0, 0, 0),) * 2,
                "channels": ((524288, 0, 0, 0),) * 2,
                "pages": ((524288, 0, 0, 0),) * 2,
                "volumes": ((524288, 0, 0, 0),) * 2,
                "permits": (),
            },
            # No complete tuple exists regardless of the first seven factors.
            0,
        ),
    )
