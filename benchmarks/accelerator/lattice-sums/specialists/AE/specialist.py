"""Bill the meter batches using at most 23 window boundaries.

The number of batches per cycle equals the window length in minutes.
Advancing a cycle adds the batch spacing to both window numbers and
preserves every comparison. Charge all batches the normal rate and add
the difference for postings in the next window. Both charges are affine
in the opening window number, so only counts and sums are needed.
"""


def solve(n, left, rel, right, yes, no, total):
    if not n:
        return 0
    spacing, phase, window = left
    posted = right[1]
    if n == 1:
        return yes[0] if posted >= window else no[0]

    cycles, tail = divmod(n, window)
    delay = posted - phase
    # At most spacing boundaries are reached, even in a complete cycle,
    # because phase < window and delay < spacing.
    reached = ((tail - 1)*spacing + posted) // window if tail else 0
    if not cycles and not reached:
        return n*no[0]

    # Window y ends just before (y+1)*window. Dividing its final minute
    # relative to phase by spacing locates the last batch before the end.
    # Only that batch can cross, since delay < spacing. Every later batch
    # in the tail contributes one to the opening sum for this boundary.
    minute = window - 1 - phase
    last_sum = late_count = late_sum = 0
    for y in range(reached):
        last, gap = divmod(minute, spacing)
        last_sum += last
        if gap < delay:
            late_count += 1
            late_sum += y
        minute += window
    openings = reached*(tail - 1) - last_sum

    if cycles:
        # Coprime spacing and window make the gaps permute 0..spacing-1.
        # Exactly delay batches cross. Finish their first-cycle sum.
        cycle_late = late_sum
        for y in range(reached, spacing):
            if minute % spacing < delay:
                cycle_late += y
            minute += window

        # The opening minute residues likewise permute 0..window-1.
        # Subtract their sum from the timestamps and divide by window.
        cycle_open = phase + (spacing - 1)*(window - 1)//2
        rise = spacing*cycles
        shifts = rise*(cycles - 1)//2
        openings += cycles*cycle_open + window*shifts + tail*rise
        late_sum += cycles*cycle_late + delay*shifts + late_count*rise
        late_count += cycles*delay

    return (n*no[0] + openings*no[2] + late_count*(yes[0]-no[0])
            + late_sum*(yes[2]-no[2]))
