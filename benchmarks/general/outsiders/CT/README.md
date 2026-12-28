# Pricing constant runs in a grayscale scanline

This application uses the `route` interface of target CT. A vertex marks
a pixel boundary. An edge from i to j replaces the pixels from i up to
but excluding j with a single gray level. A path partitions the entire row
into nonempty runs. Each run costs its squared reconstruction error plus
one fixed penalty. Each reply gives the minimum total and the number of
runs, preferring fewer runs on a tie.

For instance, pixels 0 and 4 can share a run of level 2 with squared error
8 or use two exact runs. At penalty 8 both plans cost 16, so the answer is
`(16, 1)`. At penalty 7 the answer is `(14, 2)`.

## Workloads

Both cases use synthetic rows of 32–40 grayscale pixels with levels from
0 to 255. Every interval is available. This gives a dense graph in which
long and short alternatives share many of the same pixels. The original
route example limits the distance of each leg. Here the costs come from
image content and have no fixed distance formula.

* **Ordinary** calibrates a diagram encoder on broad tone bands with small
  variations and blended edges. It quotes every integer penalty setting
  from 0 to 64.
* **Adverse** tries twelve presets on a textured thumbnail. Each pixel
  combines three neighboring random levels with weights 1, 2 and 1.
  A shorter batch gives less opportunity to share work. Fine detail can
  also change the preferred run count between adjacent presets.

A setting q charges q squared per run, in squared gray-level units.
The output describes the tradeoff curve. It excludes the image bitstream.
This model assumes fixed-size run records and no interactions between rows.
The generator uses prefix sums of levels and squares to price each interval
at its nearest integer mean, rounding halves upward. These interval costs
form the common input. The comparison starts with that graph already
available and excludes building it from pixels.

## Specialist

`special` processes the graph once in boundary order. For each boundary
it groups candidate paths by run count and keeps the least error in each
group. It builds a lower envelope of these costs over the batch's integer
penalty range, considering larger run counts first. The smaller count
takes over at the first integer penalty where it ties or beats the prior
choice. Remove any prior choice whose entire winning interval disappears.

Discarding a prefix that never wins is safe because a competing prefix at
the same boundary can take exactly the same continuation. Each extension
adds identical cost and count to the two prefixes. Binary search in the
final envelope answers each request in input order, including duplicates.

For n pixels, E edges and Q requests, a prefix can retain up to n choices.
The worst-case work is O(nE + n² + Q log(n+1)) with O(n² + Q) extra space.
The specialist pays to construct all prefix envelopes even for a small
batch. It accepts only the route operation and assumes all fees are known
up front.

Run `python3 -B check.py /path/to/trial.py` with Python 3.10 or newer.
Checks compare all four methods, enumerate small partitions and exercise
ties, missing run counts, repeated fees and empty inputs.
