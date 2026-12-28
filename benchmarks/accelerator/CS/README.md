# Supermarket shelf refill counters

A stockroom display shows how many complete six-packet sleeves will fit
in each 24-position tray. A shelf counter sends a 15-bit reading. Its
upper three bits select one of eight fixed profiles, each giving the
empty tray mass and nominal packet mass in grams. The low twelve bits
give gross mass. The profiles and readings are synthetic.

The first stage subtracts the empty tray mass and rounds to the nearest
packet, with half a packet rounded up and negative estimates clamped to
zero. The second stage divides the remaining positions by six, rounds
down and clamps at zero. The reply includes every tray in display order,
even when readings repeat. There are no adjustable fields.

## Two operating conditions

The ordinary display returns to a pinned aisle of 144 trays six times,
with five polls per visit. A settled counter retains its reading until
a purchase or refill changes the tray. Between visits the operator opens
one to three brief views of other product families with 80 to 224 trays.
These use different profiles from the pinned aisle.

During active restocking the display rotates through four banks nine
times. Each visit includes stock movements and a fresh reading for every
tray. The simulated variation is up to two grams plus one fortieth of
the net mass. Slightly different readings often yield the same packet
estimate. Consecutive frames have different lengths.

## Compiling the two stages together

For tare t, packet mass u and positive integer n, the first gross mass
giving at least n packets is `t + n*u - floor(u/2)`. This follows by
multiplying the rounded division inequality by the positive mass u.
The sleeve count drops by one at packet counts 1, 7, 13 and 19. Thus
only four cuts per profile matter, each six packet masses from the next.
For the first profile the cuts are 84, 324, 564 and 804 grams. At 323
grams three sleeves fit. At 324 grams only two fit.

The specialist builds five constant byte runs per profile inside each
call. Their concatenation maps every possible reading directly to its
final sleeve count in 32 KiB. For each new frame, an item getter gathers
the bytes in request order as a tuple of integers. An exactly repeated
frame reuses the preceding immutable reply. Only the current job owns
the table and replies.

A general runtime could use this approach for bounded integer inputs
when it can derive exact thresholds through rounding and binning. Fixed
inputs with no external dependencies make the table valid across changes
of view. If the calculation is opaque, a runtime can instead populate
slots on first use and fall back to ordinary evaluation for unseen keys.
Equal sampled outputs alone cannot establish that a whole interval is
constant. Large input domains, short jobs or changing calibrations can
make table construction or invalidation costly.

Run `python3 -B check.py` for the two generated seeds, hand-checked
rounding boundaries, every 15-bit input and retained replies. The checks
compare complete results with fresh evaluation of both stages.
