# Smaller integer products for translated scores

A long template can have only a few valid placements. Multiplying two whole packed vectors then constructs a long sequence of partial overlaps that the caller discards. The method in `improved.py` splits the summation over template entries into panels, aligns the wanted coefficients of each product, adds the products and decodes once. A regular sampling grid offers another way to reduce the dimensions.

The starting points are the packed polynomial approach in *Many translated scores from one integer product* and the packed squared errors, translated operands and scalar fallback in *Which work remains after packing the dot products?* Integer polynomial evaluation is Kronecker substitution. Blocking, splitting a sequence by residue class and changing the orientation of a stencil are established techniques. The combination here targets the size of the intermediate products.

Call `improved(payload)` with one of the following immutable jobs. It returns a plain tuple of integers.

| Payload | Required result |
|---|---|
| `("cost", prices, power, starts)` | Dot product at every requested valid start, including duplicates, for integer samples |
| `("journey", a, b)` | Number of pairs with each total from zero through the maximum sum of the two nonempty samples of nonnegative durations |
| `("patch", width, image, w, patch)` | Sum of squared byte differences at every valid placement in row-major order, with a fitting, nonempty rectangular template |

## Keeping only the needed shifts

Let m be the length of the template and r the number of consecutive scores needed. A panel of t template entries starting at j needs only the t + r − 1 input samples starting at j. Multiply that input polynomial by the reversed panel polynomial in base B. The term from input position s + i and template position i lands at exponent s + i + t − 1 − i, or s + t − 1. For a common panel width T, multiply the product by B raised to T − t. Now exponent s + T − 1 holds that panel's contribution to score s even for a short last panel. Summing before extraction gives the full score.

For example, apply weights (1, −1, 2) to (2, 3, 4, 5, 6). A two-entry panel contributes (−1, −1, −1). The last entry contributes (8, 10, 12). Moving its product one digit up aligns the sums (7, 9, 11). The implementation keeps small problems in one piece.

Each field uses 1, 2, 3, 4 or 8 bytes. For signed samples, flipping each field's top bit then subtracting the repeated high-bit mask from the packed integer represents the signed polynomial exactly. The bound m times the largest absolute input and weight magnitudes covers every coefficient of the sum, since each weight occurs at most once there. A signed field reserves a bit so the bound is strictly below B/2.

Discarding d low fields by truncation alone can borrow from the first kept score. Their combined absolute value is at most (B/2 − 1) times the sum of powers from 0 through d − 1, strictly below B raised to d divided by two. Adding half a unit at the cut before shifting therefore recovers the exact upper polynomial. Biasing its wanted fields by B/2 makes each nonnegative without overflow. Flipping those bits back and keeping the low r fields recovers signed two's-complement results. Unsigned scores only need truncation.

## Applications

* **Costs.** Crop to the requested span. For starts separated by multiples of g, split samples and weights into g lanes by position modulo g. After zero padding to complete a lane group, each start moves every lane by the same number of lane positions. Add all lane products with the same alignment rule. Repeated, unsorted starts select the same scores in caller order. Very wide common origins can be removed before packing. Writing the samples as A + c and the weights as D + e requires adding c times the sum of the original weights and e times the window sum of A. Sparse demand or residuals too wide for the fields use direct integer dot products.
* **Journeys.** With a sufficiently wide duration range, subtract each leg's minimum and find the common divisor of all residuals. A pair then has duration equal to the sum of the minima plus that divisor times its reduced sum. Multiply histograms on the reduced grid and expand into an initially zero output. Both histogram multiplicities and every bin fit the pair count bound. For large pair counts, each bin is also bounded by either histogram's peak times the opposite sample count. Very sparse reduced supports fall back to counting distinct pairs.
* **Patches.** Zero gaps between template rows provide the image stride. A transpose can shorten this padded template, with the result restored to row-major order. The dot product uses the same panels as costs. Packed sums of squared pixels plus the template norm minus twice the dot give squared errors. Every intermediate window in the retained span, including row crossings subsequently omitted, matches one image byte to each template byte. The final bound is 65,025 times template area. A flat template allows the whole dot product to disappear by squaring each pixel's difference from the constant first.

For pixel lookup, write D = 65,536 and L = D raised to 256. The packed ones J are (L − 1) / (D − 1). If R and Q pack the integers 0 through 255 and their squares respectively, subtracting adjacent digits gives

```
(D − 1) R = 255 L − (J − 1)
(D − 1) Q = 65025 L − 2 R + (J − 1)
```

Three exact divisions by a small integer build the table inside the call. For a constant c the table becomes Q − 2cR + c²J. Each entry fits two bytes. Two byte translations spread it into the chosen fields. Box sums use geometric series by doubling, or one exact division for long runs with a small radix divisor.

A further use is computing the response of a long vibration filter at decimated sample positions. The same lane split works whenever the requested shifts share a grid and the coefficients admit an exact bound.

## Work and limits

With field width b bits and multiplication cost M for equal-sized operands, T at least r gives at most ceiling(m/T) products of at most b(T + r − 1) bits per operand. Work for these products is bounded by that count times M at this length. Panel reads cover `m + ceil(m/T) × (r − 1)` input fields. Packing still reads the entire cropped input and template. The packed buffers use space linear in their field counts at fixed width. Unordered requests can also require a set of all distinct starts. For a fixed field width and narrow output, the product work grows linearly in the template length when T stays fixed. With growing magnitudes the fields themselves can grow or require fallback.

The implementation aims for T equal to the larger of twice r and about 512 bytes of fields, keeping a single product when two such panels suffice. These are heuristic choices. The following dimensions come from the deterministic checks. Counts are in coefficient fields before any internal large-integer multiplication algorithm.

| Check | Whole product | Reduced products |
|---|---|---|
| 33 shifts of 2,048 weights | 2,080 × 2,048 | 12 of 202 × 170 and one of 40 × 8 |
| 64 starts spaced by eight | 1,013 × 509 | 8 of 127 × 64 |
| Durations on a 32-minute grid | 1,573 × 1,168 | 47 × 37, followed by a 2,740-bin output |
| Vertical 11-pixel template | 960 × 481 | 960 × 11, plus transposition |

In the first example the left factors contain 2,464 fields across panels, including the overlaps. The earlier whole-product methods use a left factor of 2,080 fields. Smaller products bring more calls, slicing and additions. In the second example, adding a request at offset 7 destroys the shared spacing. The method then pays discovery costs and uses the whole product. Scalar choices, strides, transposition and origin removal can all lose when setup dominates.

The ordinary dense cost and image examples still use one product at their original dimensions. The widely spaced weekly requests still use 1,920 scalar terms. Journey output expansion, input scanning, normalization, result ordering and storage all remain real costs. The counts do not establish runtime gains.

## Verification

Run `python3 -B check.py trial.py competitor.py` with the two trusted source files. The checks compare all five implementations on both visible seeds and additional inputs covering signed borrows, field widths, huge origins, irregular offsets, short final panels, repeated requests, sparse durations, flat images, clipped placements and transposed results. The run covered 61 jobs and 12,278 returned integers per implementation. All 305 complete replies matched the direct definition, including integer types and order, and were rechecked after the other jobs.
