# Sizing conveyor totes for a packing carousel

A conveyor feeds a 48-position carousel in equal groups. Each request asks how
many identical cartons to load in a single tote. A cycle must divide evenly
into groups. A zero reply routes the order to a separate station. Requests are
independent capacity checks, so one reply never consumes space for the next.

## Data and rules

In `workload.py`, select a payload from `cases(seed)` and pass it to
`special(payload)`. Each WATCH frame applies all absolute field replacements
before any request. Each reply row is an ordered tuple of final group sizes,
including duplicates, equivalent to applying `score` then `post` to each
request. The application uses 88 fixed fields.

* Lanes L0 through L7 have suffixes `_x`, `_y` and `_z` for usable tote dimensions,
  `_g` for the net load allowance in grams from 0 to 65535, and `_on` for a
  running lane (1) or a paused lane (0).
* Carton profiles C0 through C15 have the same three dimension suffixes for
  outer dimensions. All dimensions are integers from 1 to 2000 mm.
* Each request is a 24-bit integer. Bits 8 through 23 hold carton mass in
  grams from 1 to 65535. Bits 5 through 7 select the lane, bits 1 through 4
  select the carton profile and bit 0 permits tipping when set.

For each allowed orientation the packer multiplies the whole numbers of
cartons that fit along the three axes. It can rotate cartons on the floor and,
with permission, put either side upright. Each tote uses a uniform rectangular
grid with one orientation. Staggered rows and mixed orientations are outside
the model. The score is the smaller of the best grid count and the number the
lane can lift. A paused lane scores zero. The final group is the largest
positive divisor of 48 within that score, or zero if none fits.

For example, a 300 × 200 × 120 mm tote can hold eight tipped 100 × 60 × 150 mm
cartons in two layers of four. Upright cartons are too tall. With a 3600 g
allowance, cartons of 451 g score seven and cartons of 600 g score six. Both
orders use groups of six.

## Reusing results across masses

The low byte identifies one of 256 combinations of lane, profile and tipping
permission. The specialist computes the first group that fits the grid in
descending group order on demand. Separately, each lane has one lazily built
table of mass limits. A group of size `p` passes the weight test exactly when
the mass is at most `allowance // p`. Paused lanes use an allowance of zero.

These limits increase or stay equal as groups shrink. A binary search starting
at the grid limit therefore finds the largest feasible group. Appending eight
one bits to each mass limit allows comparisons with the whole request code.
A final ceiling covers diversion. Overweight cartons can bypass geometry.

For a positive result the valid mass interval ends at the selected limit and
excludes the previous eligible limit. If geometry already rules out all larger
groups, the interval starts at one gram. The specialist retains one interval
and answer per low byte. Overweight orders can reuse zero above the allowance.
If no carton fits the grid, zero holds across all masses. Another mass in
a saved interval has the same reply even if its raw score differs.

A real lane edit clears its 32 intervals and either its weight table or its
grid entries. A profile edit clears both orientations across eight lanes for
that profile. This matters even when the last reply stays equal. Lowering the
example allowance to 3599 g leaves 451 g at six but moves 600 g to four.
All tables start empty for each call. Their size is independent of how many
different masses appear.

## Transfer and limits

A runtime can separate a small structural key from a numeric input and store
an interval alongside the final answer and its dependencies. A capacity rule
followed by a fixed choice of batch sizes gives the same opportunity in job
scheduling. The operator must supply valid bounds or the runtime must derive
them from known rules. Equal samples alone cannot justify skipping unseen
inputs. Alternating across boundaries replaces the single saved interval,
and frequent edits can discard entries before reuse. Setup includes decoding
the fields and allocating tables even for a short stream.

## Checks

Run `python3 -B check.py` with Python 3.10 or newer. Each stream has 28 waves.
Ordinary traffic draws 70 percent of requests in expectation from a stable
pool of 24 entries and weighs the rest individually. Adverse traffic reduces
that share to 8 percent and replaces totes on three to six lanes per wave
after the first. Both streams include possible pauses and carton corrections.

The checker compares complete replies against direct evaluation and an
independent enumeration of orientations and divisors. It covers both visible
seeds, a hand calculation, the full low byte range and mass boundaries. It
also counts first occurrences of request codes whose preceding request with
the same low byte had the same positive group with no relevant edit between
them. These are guaranteed interval hits on new codes. The denominator counts
distinct codes in the stream. Zero replies are excluded from the numerator.
