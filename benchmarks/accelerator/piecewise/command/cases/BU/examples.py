"""Waste at the two ends of a print run and a mirrored file transfer."""


def cases():
    # Label pitch grows one micrometre per impression. The middle
    # stock needs wider gaps. Setup wastes one full first pitch and
    # shutdown wastes two full final pitches, in addition to the gaps.
    labels = 200_000
    pitch = ("+", 120_000, "x")
    gap = ("if", "<=", 1, -199_999, 50_000 * 149_999, 2300, 1800)
    repeats = ("if", "==", 1, 1 - labels, 0,
               ("if", "==", 0, 1, 0, 1, 2), 0)
    trim = ("+", gap, ("*", pitch, repeats))

    # Sum discarded byte-ticks over every possible payload stop count.
    # Each of two mirrors holds a 4096-byte header for one tick, then
    # adds one byte per tick. Together they hold (x+1)*(8192+x) byte-ticks.
    # At zero nothing started. At the final count both copies are kept.
    stops = 10**15
    last = stops - 1
    held = ("*", ("+", "x", 1), ("+", 8192, "x"))
    partial = ("if", ">", 0, 1, 0, held, 0)
    discarded = ("if", "==", 1, -2 * last, last * last, 0, partial)

    return (("labels", labels, trim), ("mirrors", stops, discarded))
