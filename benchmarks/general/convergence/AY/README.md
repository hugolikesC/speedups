# Horizontal blur at raster crop boundaries

A raster editor needs the filter value immediately to the left of each
requested crop. It can start at a saved point on that scanline or at the
left image border. The intervening pixels lie outside the crop, so only
the final value is needed to begin rendering the visible part.

Each event is one grayscale byte. The state is the previous filtered
intensity. Average the state and the incoming pixel, rounding a half up
toward white. All 256 intensities are valid as states and as events.
No event resets every starting state to the same value. A history with
no pixels retains its initial intensity.

For example, starting at 100, pixels 61, 60 and 100 produce successive
states 81, 71 and 86. The answer for that scanline is 86.

## Synthetic scanlines

Each job mixes 48 short gaps of 0 to 15 pixels with 16 prefixes of
2,048 to 6,144 pixels from wide rows. Starting values favor white
backgrounds, followed by black and a range of intermediate tones.
The generator draws background gaps, solid fills, narrow strokes and
linear gradients. The transition table stays fixed across jobs.

## Exact computation

The specialist walks up to eight pixels directly through the table for
short histories. For longer rows, let x be the state entering the final
eight pixels. Repeated integer division gives the final state as
`(bias + x) // 256`. The bias is 255 plus the eight pixel values weighted
by successive powers of two from 1 for the oldest to 128 for the newest.
The 255 accounts for the rounding increments.

Since x is a byte, it can add at most one to `bias // 256`. It adds that
unit exactly when x exceeds `255 - (bias % 256)`. To move a threshold t
backward across pixel p, replace t with `2*t - p`. This follows because
`(old + p + 1) // 2 > t` holds exactly when `old > 2*t - p`. A pixel equal
to t leaves the threshold unchanged, so a block of matching pixels can
be skipped after checking it. A negative threshold always succeeds and
one at least 255 always fails. Otherwise the initial state decides.

This reasoning depends on this specific rounding rule and transition
table. A full scan can still be necessary. Each pair of pixels 140 and
110 returns both 120 and 121 to their respective starting values.
Worst-case work is linear in total pixels plus the number of histories,
with constant scratch space per scanline beyond the ordered answers.

Run `python3 -B check.py` with Python 3.10 or later. The checks compare
with forward replay for both seeds, all single transitions, empty inputs,
constant runs, gradients, long alternating inputs and retained answers.
