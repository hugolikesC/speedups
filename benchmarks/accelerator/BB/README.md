# Reviewing figure placements across print editions

A print editor has tentative page breaks for several editions of an illustrated guide. Each edition uses the same figures, but local inserts leave different amounts of space for them. While the editor adjusts captions and image heights, the preflight panel shows the eight placements most likely to need a page break. The panel reports a full ranking of those eight even when everything fits. It evaluates existing break proposals and leaves reflow to the editor.

## Inputs and ranking

A placement is the integer `32 * free + figure`. The figure slot ranges from 0 to 31, and free space ranges from 0 to 255 whole body lines of 12 points each. Positions identify placements. Two equal items in different editions can both win.

Every job supplies 101 integer fields. The five shared fields are `visible` (0 or 1), `below` and `beside` (positive caption widths in character cells), `leading` (positive points per caption line) and `gap` (nonnegative points). Each slot i supplies `art_i` (nonnegative image height in points), `text_i` (nonnegative caption length in cells) and `side_i` (1 for a side caption, 0 for a caption below). A frame applies its entire batch of replacements before review.

The proof uses fixed-width text wrapped at cell boundaries. Hidden or empty captions take no space. Otherwise caption height equals the number of lines rounded up times the leading. A side caption shares the image's vertical extent, so the taller one determines the required height H. A caption below adds its own height and the gap to the image. This makes the active dependencies vary by figure and mode.

The score is the shortage in points, H minus 12 times the free lines. The second stage rounds the shortage up to whole body lines. A negative answer counts whole lines to spare. For example, a 24-point image plus a 3-point gap and one 12-point caption line requires 39 points. With three free lines it needs one more line. With five free lines it has one whole line to spare. Rank by decreasing rounded shortage, breaking ties by increasing zero-based position.

## Two uses of the panel

The ordinary stream has four editing sessions on the same main layout. Changes include small caption revisions, switching a caption to the side, image resizing and quiet redraws. Between sessions the editor proofs a narrow supplement using disjoint figures, hides its captions and returns to the main book. The adverse stream imports a new booklet for each export. Figure slots are reused for new material, with fresh editions and page breaks.

## Specialist

For integer free space f, `ceil((H - 12*f) / 12) = ceil(H / 12) - f`. Compute the rounded requirement L once per figure at zero free space. The first frame and shared style edits rebuild all 32 values. Local edits refresh just the named figures. Even a change in raw height can leave L untouched.

For n positions the smallest packed key `(f - L) * n + position` wins. The position fits in the remainder, including for negative keys. A per-job dictionary uses the exact ordered item tuple to recognize layouts across interruptions. The first visit heapifies all keys and pops eight. If the vector of rounded requirements matches the last visit, its answer still applies.

On the first changed revisit, group positions by figure and sort each group by `f * n + position`. Each group's keys shift uniformly with L, preserving their order and successive differences. Keep the head and the jumps to the next seven members. A ninth member always has eight predecessors in its own group.

Compare each changed group's old and new head keys with the previous eighth key. If both are strictly larger for every changed group, no prior winner changed and no outsider can enter. This test includes position, which matters at the cutoff. Otherwise merge the shifted group heads with a min-heap, advancing the winning group after each extraction. This gives the same eight positions as sorting the complete frame.

## Costs and transfer

First visits cost O(n + k log n) for k winners. Building a group plan costs up to O(n log n) on a changed revisit. With g active groups the head checks cost O(g) and a merge costs O(g + k log(g + 1)). Recognizing an ordered tuple can still take linear work for hashing and equality. Plans, keys and saved results stay local to one job. Space grows with the total sizes of distinct layouts plus the output. Fresh exports get little reuse, and a global style edit can recompute unused slots.

A runtime could separate a shared calculation from a per-position offset when it can prove that the offset passes through the final rounding exactly. It could then track dependencies per group, keep ordered group prefixes for recurring views and validate the previous cutoff before merging. Exact offsets in output units are essential to this version. Fractional line offsets or clipping can create new ties within a group and change which position comes first. Without that proof the runtime should evaluate the affected positions directly.

Run `python3 -B check.py` to compare all positions returned by the specialist with a fresh stable ordering. The checks cover both streams for seeds 1 and 2, hand-calculated rankings, cutoff ties, hidden edits, retained answers, interrupted layouts and frame lengths from 8 to 2048.
