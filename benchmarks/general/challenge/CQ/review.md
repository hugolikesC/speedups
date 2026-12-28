# Packed records as a competing baseline

The changed-span method can transfer to fixed-width previews whose records
convert independently. Its strongest limitation is distance between edits.
Changing just the first and last records forces a full render after the
integer conversion and difference scan. Dense crossfades do the same.
A cheap bulk renderer therefore changes the break-even point.

The competitor converts an entire changed page in parallel using fields
of one Python integer. It keeps only the previous page for equality reuse
and rebuilds masks when the length changes. It needs no change log.

- RGB uses 24-bit lanes. The weighted sum including rounding is at most
  65,408, so taking the middle byte gives the exact luma without carry.
- Replenishment adds 512 before subtraction. Each lane then lies in
  [2, 767]. Bit 9 selects the low byte exactly when the deficit is
  nonnegative.
- For minute m, the numerator `17*m + floor(m/16) + 7` exceeds
  `1024*m/60` by `7 - m/240 - frac(m/16)`, between 0 and 7 over
  0–1439. This is less than the smallest gap to the next multiple of
  1,024. Shifting by ten gives the hour h. Then `m + 196*h` packs the
  minute remainder and hour into two bytes for digit translation.

Both designs perform linear work on changed pages and use temporary space
proportional to page size. The packed method pays for several full-width
integer operations and output copies even on a one-record edit. It fits
bounded integer transforms with provable carry limits. Arbitrary callbacks,
variable-size results and cross-record state need other techniques.

Run `python3 -B check.py PATH_TO_TRIAL_PY` to compare complete ordered
outputs, exact types, resizes and retained answers.
