# Airbrush edits to a raster selection mask

Each history records the dabs reaching one pixel of an 8-bit mask over an editing session. Zero means unselected and 255 fully selected. The output is the tuple of final pixel values in input order. Dabs add or remove coverage, clipping to the byte range after every action.

Codes 0 through 7 add 1 through 8 units. Codes 8 through 15 subtract 1 through 8 units. No single action resets the pixel. For example, starting at 250, code 7 raises the value to 255 and code 13 lowers it to 249. Applying the net change just once would give 252.

## Synthetic strokes

Each seed produces 48 to 56 independent histories with 8 to 12 passes per pixel. A pass uses one tool direction and a steady flow of 1 to 8 units in quarter-unit increments. A fractional carry distributes this flow over four integer dabs. For example, a flow of 1.5 can alternate between 1 and 2. The pattern repeats for 90 to 180 dabs, followed by 3 to 13 irregular pressure changes. The event stream contains the actual dab codes. Replay needs no brush settings or carry.

## Manual replay

The solver recovers each signed step from the transition at zero or 255. It uses ordinary forward replay if the length times the largest step magnitude is below 255. Otherwise it visits events backward, tracking the running sum and its highest and lowest values, including the initial zero.

Until the bounds meet, the suffix maps any incoming value to that value plus the running sum, clipped between the highest sum and 255 plus the lowest sum. Prepending a step shifts the possible output range of the unclipped sum. If the new sum reaches the previous upper bound, all inputs give that upper bound. If the new sum plus 255 reaches or falls below the previous lower bound, all inputs give that lower bound. Either case permits stopping. Otherwise the interval narrows to its intersection with the shifted range and replay continues.

The solver uses constant working space per pixel. Alternating opposite steps can leave the full history to inspect. The interval rule requires clipped additive changes. It does not model opacity blending, spatial filters or interactions between pixels.

Run `python3 -B check.py` with Python 3.10 or newer to compare against chronological replay, including empty input, all single transitions and saturation boundaries.
