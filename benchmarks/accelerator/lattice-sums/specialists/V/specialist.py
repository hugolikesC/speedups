"""Sum the photographic motion score using the second sample's phase.

Both samples advance by the same odd step. Their separation k is less
than a pixel. The nonzero charge is brightness times the cubed distance
past the edge of the first pixel. The other branch contributes zero.

For rightward motion, let r be the first sample's position within its
pixel. A crossing means r+k >= scale, so the second phase is r+k-scale
in 0..k-1. All other second phases are at least k. For leftward motion
use the negated second coordinate. Its phase is k-r in 1..k for r < k.
For r >= k the phase is zero or greater than k. In either direction the
positive contributions are precisely the cubes of phases 1..high.
"""


def solve(n, left, rel, right, yes, no, total):
    """Evaluate the generated unequal-pixel comparison in constant space."""
    if not n:
        return 0
    speed, start, scale = left
    phase = right[1]
    # The coefficient of y cubed is brightness times (+/-scale) cubed.
    if speed > 0:
        high = phase - start - 1
        weight = -yes[9]
    else:
        high = start - phase
        phase = -phase
        speed = -speed
        weight = yes[9]

    # Scales are 16 or 32. Masking implements the floor remainder even
    # for negative positions. Odd speed permutes the phases once per cycle.
    bits = 4 if scale == 16 else 5
    weight >>= 3*bits
    mask = scale - 1
    count = n & mask
    cycles = n >> bits
    triangle = high*(high+1)//2
    whole = triangle*triangle
    if not count:
        return cycles * (whole*weight)

    # Either add a prefix or remove a shorter suffix from one extra
    # cycle. Walking backwards from pair -1 visits that suffix exactly.
    # At most 16 positions remain, independent of the exposure count.
    remove = count + count > scale
    if remove:
        count = scale - count
        speed = scale - speed
        phase += speed
    tail = 0
    for position in range(phase, phase + count*speed, speed):
        value = position & mask
        if value <= high:
            tail += value*value*value
    if remove:
        return weight * ((cycles+1)*whole - tail)
    return weight * (cycles*whole + tail)
