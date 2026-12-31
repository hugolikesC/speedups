# Thread for every rectangular border

On an n by n chart, a span of w cells has n − w + 1 placements along either axis. Their frequencies sum to I = n(n + 1)/2 intervals. Weighting by w gives I(n + 2)/3 cells. Pair each interval with all I choices on the other axis. With horizontal and vertical stitch lengths summing to s and a tail allowance t per rectangle, the total is I² times (2s(n + 2) + 3t) divided by three.

Lengths use tenths of a millimetre. The generated limits give s at most 60 and t at most 800. Through n = 3000 the numerator fits signed 64-bit arithmetic. Larger charts use exact factor cancellation before three arbitrary-precision multiplications. Even tripling the weight stays below 361 trillion through n = 10¹².

The formula assumes uniform stitches and one allowance per placement. Corner reinforcement and trimming losses are excluded.
