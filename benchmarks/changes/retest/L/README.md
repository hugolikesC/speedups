# Photo masks and icon layout

[The two journals](cases.py) use invented pixel values, brush paths and icon dimensions. `cases(seed)` uses a local `Random(seed)` and yields a name, evaluator, initial state and materialized list of frames for each journal. Apply every edit in a frame, removing entries whose new value is `None`, then evaluate its requests in order.

## l-mask-preview

A 64×40 grayscale image has a source, a retouched layer and a painted mask. Each `proof/x,y` request returns 64 bytes for an 8×8 tile in row-major order. The layer weight at a pixel is the mask byte times the global opacity divided by 65,025. Linear interpolation in sample space rounds once to the nearest integer.

A feathered brush paints a band while the viewport pans. Whole mask tiles are written, including unchanged neighbors. Erasing can remove a mask tile. Zero opacity skips the mask and retouched layer. A missing or empty mask skips the layer. A comparison with the original hides an edit until the effect is restored. The last opacity adjustments request the full image. These 29 frames contain 870 requests. The example omits color management and image decoding.

## l-icon-atlas

An atlas packs 28 sprites left to right in the given order. A size is a square side in pixels or two bytes for width and height. A new shelf starts below the tallest sprite on the previous shelf, separated by the chosen gap. A sprite that exactly fits stays on its shelf. Missing or oversized sprites are skipped.

Each `box/name` request scans the packing order until it places the requested icon. It returns `x,y,width,height` as text or `None` for an omitted icon. Resizing the sheet affects every query. Reordering icons changes which sizes each query reads. A selected icon can be requested twice. The final edits replace an asset and adjust spacing. The 20 frames contain 564 requests. A bulk renderer could pack all rectangles in one pass. This journal models individual geometry queries.

## Reproduce

Run `python3 -B check.py 313` with Python 3.10+ and the standard library. The seed is optional. The checks independently blend the complete image with integer weights, partition all shelves before placement, compare exact output types and values, and verify changes in read sets. Each printed median measures seven complete direct runs after two warmups, including state setup, edits and output lists. Generation and checks are outside the timer.
