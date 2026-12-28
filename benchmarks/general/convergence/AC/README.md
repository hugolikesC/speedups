# Carrying a grayscale filter across tile boundaries

An image editor needs the starting shade for each row of a tile to the
right of an edited region. Its horizontal smoothing filter takes the
integer part of the average of the previous filtered shade and the next
source pixel. The editor needs only the final shade of each preceding
row to initialize the next tile.

Each history gives the incoming shade and the source bytes in left-to-right
order. Both shades and pixels range from 0 to 255. A row starting at 80
with pixels 120 and 160 passes through 100 and ends at 130. Empty rows
retain their incoming shade. The result is a tuple in original row order.

## Inputs

Each seed produces a 4,096 by 24 grayscale strip with 98,304 pixel events.
The background interpolates control points 64 pixels apart, with small
variations from pixel to pixel. Solid rectangular overlays can cross the
tile edges. The generator samples the incoming shade of each row separately.
The same 256 by 256 transition table applies to all strips. No individual
pixel overwrites every possible incoming state.

## Exact calculation

For rows shorter than eight pixels, the specialist follows the table.
For a longer row, let P be the sum of the last eight pixels weighted by
1, 2, 4, 8, 16, 32, 64 and 128 from left to right. If s enters those eight
steps, the final shade is the integer quotient of P + s by 256. This
follows by expanding the averages. Each step adds a whole pixel before
halving, so a fractional remainder from the previous step cannot change
the next integer quotient.

Write P as 256q + r with 0 ≤ r < 256. Only q and q + 1 are possible.
The higher value requires s ≥ 256 − r. Pull this threshold t backward
through a pixel x by replacing t with 2t − x. A threshold at most zero
guarantees the higher answer. One above 255 guarantees the lower answer.
Otherwise continue to the incoming shade and compare it with t.

Eight zero pixels force zero, but a long history can still depend on
its initial shade. Repeating 102 then 99 preserves both 99 and 100.
For a constant tail of at least eight nonzero pixels, the threshold
equals that pixel. The specialist skips the run with a byte-string trim.
Trimming can copy the remaining prefix. Worst-case work is linear in row
length, with up to one row of temporary storage. The shortcut depends on
rounding down at each step and returns only the final shade of each row.

Run `python3 -B check.py` with Python 3.10 or newer for chronological
reference checks on both seeds, every individual transition, empty inputs,
rounding boundaries, long histories and saved results.
