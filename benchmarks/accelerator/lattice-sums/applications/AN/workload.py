"""Quote cuts across a continuous roll of patterned upholstery fabric.

All distances are whole millimetres from a registration mark near the
first cut. The cloth extends on both sides of that mark. A printed motif
repeats every pitch millimetres. The cutting plan puts each cut at the
nearest gap between motifs, breaking ties in the direction of feed.
Nominal positions stay on the original layout even after a cut moves.

Floor division gives the index y of the last gap at or before the nominal
position, including for negative positions. Adding half a repeat before
flooring gives the nearest gap index z. When y < z the cutter advances
one gap from y, otherwise it uses y itself.

The synthetic quote is in hundredths of a cent. Each cut has a flat fee
and a charge proportional to squared displacement in mm² to allow for
rework. Advancing beyond the layout mark adds an overrun fee.
"""

from random import Random


def _charge(feed, offset, pitch, fee, rate):
    # Expand fee + rate * (feed*x + offset - pitch*y)^2.
    return (fee + rate*offset*offset,
            2*rate*feed*offset, -2*rate*pitch*offset,
            rate*feed*feed, -2*rate*feed*pitch, rate*pitch*pitch,
            0, 0, 0, 0)


def generate(seed, n):
    rng = Random(seed)
    pitch = 2 * rng.randint(25, 45)
    # Each phase step covers at least a quarter repeat and less than half.
    # It takes at most two steps to cross the next half-repeat boundary,
    # and one step cannot cross two. No three cuts in a row use one rule.
    drift = rng.randint((pitch + 3) // 4, 2*pitch // 5)
    feed = rng.randint(3, 5) * pitch + drift
    phase = rng.randrange(1 - pitch, pitch)
    fee = rng.randint(250, 700)
    overrun = rng.randint(40, 150)
    rate = rng.randint(1, 3)
    # Feed is at most 486 mm and either offset has magnitude below 180 mm.
    # Even the largest squared term has coefficient at most 3 * 486**2.
    left = (feed, phase, pitch)
    right = (feed, phase + pitch // 2, pitch)
    yes = _charge(feed, phase - pitch, pitch, fee + overrun, rate)
    no = _charge(feed, phase, pitch, fee, rate)
    return n, left, "<", right, yes, no


def direct(n, left, rel, right, yes, no):
    """Measure each cut's distance to its chosen gap and bill it once."""
    assert rel == "<"
    feed, phase, pitch = left
    step, shift, divisor = right
    # The y² coefficient gives the common rate times pitch². Remove the
    # displacement at x=y=0 from each constant to recover the flat fees.
    rate = no[5] // (pitch*pitch)
    advance_fee = yes[0] - rate*(phase - pitch)**2
    regular_fee = no[0] - rate*phase**2
    total = 0
    for x in range(n):
        prior, distance = divmod(feed*x + phase, pitch)
        nearest = (step*x + shift) // divisor
        if prior < nearest:
            distance = pitch - distance
            total += advance_fee
        else:
            total += regular_fee
        total += rate*distance*distance
    return total
