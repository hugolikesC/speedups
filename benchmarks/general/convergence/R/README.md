# Replaying an additive airbrush on a layer mask

An editor keeps brush hits for each pixel of an eight-bit mask. Rebuilding a tile requires the final coverage at every pixel, in row order. A paint hit adds coverage and an erase hit removes it. Each hit clips the result to the range 0 through 255. This brush uses additive mask adjustments and assumes a fixed pixel grid with no blending between neighbors.

Event codes 0 through 15 add 1 through 16. Codes 16 through 31 subtract 1 through 16. Starting at 250, a hit of +16 gives 255 and a hit of −8 then gives 247. Reversing the hits gives 255. Summing the adjustments and clipping only once would lose this distinction.

## Synthetic tile

The tile has eight rows of eight pixels. It starts with a feathered edge and a little variation in each column. Each of 32 passes crosses the tile horizontally or vertically with 64 dabs. The path and peak strength interpolate between random endpoints in each pass. Positions use eighths of a pixel.

A dab reaches pixel centers within a five-pixel radius. Its strength decreases linearly with squared distance, rounded up inside the disk. Outside the disk it leaves no event. Nearby pixels therefore share parts of the stroke history with different strengths. No single event maps every input to one value.

## Manual implementation

The two endpoints of a transition row sum to 255 plus its signed adjustment. The code recovers those adjustments from the supplied table on every call.

Read a pixel's events backwards, accumulating the signed sum. Include zero for the empty suffix. Let the largest sum seen be H and the smallest be L. Until the output becomes fixed, the suffix maps an incoming value to that value plus the current sum, clipped between H and 255 + L.

To see why, prepend one hit to a suffix of sum T. Clipping that hit before adding T is equivalent to clipping afterwards between T and 255 + T. The suffix already clips to a narrower interval inside those bounds, so the wider clip is redundant.

With a new sum S, possible inputs now shift into the range from S to 255 + S. If S reaches or exceeds 255 + L, every input gives 255 + L. If 255 + S falls to or below H, every input gives H. Either case ends the scan. Otherwise the intersection of the two ranges gives the new bounds, exactly the update of the running extrema.

Sixteen hits of +16 guarantee saturation. Alternating +1 and −1 can require the entire history. The implementation stores one adjustment per event type and a few integers per active pixel. Its rule depends on clipped addition and would need a different derivation for alpha compositing.

Run `python3 -B check.py` with Python 3.10 or later to compare against chronological replay.
