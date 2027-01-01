"""Sum label spill by visiting only the label edges in a short film segment.

Removing whole pitches from the feed leaves a positive advance coprime to
the pitch. A cycle takes as many wraps as there are millimetres in a pitch.
It visits each start position once and spills 1 through width-1 once each.

For the tail, take whichever is shorter of the prefix and the omitted suffix.
Its unwrapped phase spans at most half the advance in pitches. Thus the
loops below visit at most 24 edges, even on the largest valid schedule.
"""


def solve(n, left, rel, right, yes, no, total):
    if n < 2:
        return yes[0] if n and yes[0] > 0 else 0

    feed, phase, pitch = left
    w = right[1] - phase  # width minus one
    if n == 2:
        # Both the advance and its complement exceed w. Consecutive
        # spills are impossible, and a wrapped second start is clean.
        first = yes[0]
        if first > 0:
            return first
        second = first + feed % pitch
        return second if 0 < second <= w else 0

    if n < pitch:
        cycles, tail = 0, n
    else:
        cycles, tail = divmod(n, pitch)
        if not tail:
            return cycles * (w*(w+1)//2)

    advance = feed % pitch
    spill = 0
    if tail + tail <= pitch:
        # At a boundary k*pitch write g = k*pitch - 1 - phase.
        # Its seam must satisfy 0 <= g - x*advance < w. As w < advance,
        # only x = g//advance can spill. Its spill is w minus the residue.
        for g in range(pitch-1-phase, (tail-1)*advance+w, pitch):
            residue = g % advance
            if residue < w:
                spill += w - residue
        if not cycles:
            return spill
        return cycles * (w*(w+1)//2) + spill

    # Represent the missing wraps by negative x immediately before zero.
    # Their g lies in [-missing*advance, 0). Mirroring with h = -1-g
    # makes the candidates phase, phase+pitch, ... and changes the residue
    # to advance-1-(h % advance). Subtract their spill from a full cycle.
    cutoff = advance - 1 - w
    for h in range(phase, (pitch-tail)*advance, pitch):
        residue = h % advance
        if residue > cutoff:
            spill += residue - cutoff
    return (cycles+1) * (w*(w+1)//2) - spill
