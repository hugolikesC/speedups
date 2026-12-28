# Choosing fill labels for handmade pottery

A pottery studio plans cup and bowl inventory before firing. A stock card needs the largest standard fill volume that leaves at least ten percent headroom. The studio revises the expected shrinkage of a clay lot as test tiles come back. One small revision can change the input for every piece in the lot.

Each frame is a complete inventory in display order. There are no separate settings. Each item packs four unsigned bytes, most significant first, giving the internal rim diameter, internal base diameter and depth in whole millimetres, then the expected linear shrinkage in parts per thousand. Measurements range from 1 to 255 and shrinkage from 0 to 255. Repeated measurements may describe different pieces and retain their separate positions.

## Calculation

Approximate the cavity by a truncated cone with uniform shrinkage, using 22/7 for pi. For rim diameter a, base diameter b, depth h and shrinkage r, define

    G = h × (a² + ab + b²)
    N = G × 11 × (1000 − r)³
    D = 42 × 1000⁴

The score is N divided by D, rounded down to whole millilitres. The second stage rounds 90 percent of that integer down and selects the largest stocked label no greater than this amount. Zero means that even the smallest label is too large. The stock list ranges from 60 to 4,000 ml.

A cylindrical cup 100 mm across and 100 mm deep with shrinkage of 100 parts per thousand has a score of 572 ml. The 514 ml fill limit admits a 500 ml label. Rounding order matters. A 100 mm cylinder only 17 mm deep with no shrinkage has a score of 133 ml and a fill limit of 119 ml. Its label is 90 ml. Using the unrounded capacity for the headroom calculation would incorrectly admit 120 ml.

## Inventory changes

The ordinary stream starts with four lots of 46 to 58 pieces. Each subsequent review revises one lot's estimate by one to eight parts per thousand. A piece may also be added or rejected. The adverse stream compares four nearby firing estimates for each of six mixed loads of 164 to 252 pieces. Between trials the shrinkage byte changes on every piece. The next load brings new measurements. Both streams contain 24 frames.

## Specialist and transfer

For any positive label L, the label is available exactly when

    N ≥ D × ceil(10L / 9).

The right side is the smallest numerator whose whole-millilitre score permits L. The specialist builds these cutoffs once per job and searches them with equality included. This preserves both rounding steps without performing either division per piece. It also builds the 256 shrinkage factors once.

The geometry cache uses only the three measurement bytes. The final label cache uses the entire item. After two probed frames with fewer than one hit per sixteen items each, the specialist bypasses the final cache for three frames while retaining geometry reuse. This policy affects work only. All tables and caches belong to one call.

A general runtime could use the same approach for a pure calculation split into stable measurements and changing settings. It needs a proven dependency key for each part. An ordered output scale after monotone integer rounding can use exact input cutoffs when the rounding rules are known. Caching can waste space on one-off designs, and a bypass can miss a sudden return to familiar stock. Real firing can distort the shape, so the labels are planning estimates.

Run `python3 -B check.py` for fresh per-item comparisons, separate volume and label checks, retained replies, hand-calculated cylinders, all shrinkage codes and both sides of every label threshold.
