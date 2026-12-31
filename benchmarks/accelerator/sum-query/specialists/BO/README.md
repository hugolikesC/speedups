# Summing cabinet quote balances

This control assumes the cabinet query's four tables, field order and
pricing formula. Slides must be strictly shorter than the available depth.
Boxes match slides by system. Fitters qualify at or above the required
grade. A system may span multiple lengths.

Group slides by system and length, and boxes by system and grade. Record
counts and sums of prices and minutes. Binary search assigns each order
to its longest eligible length. Suffix sums give each length its order
count, cabinet count, drawer count and budget. Combining these with slide
groups gives counts per system, installation minutes and remaining budget.

Apply inclusive search to fitters, summing rates, alignment charges and
travel fees. Each box group combines one system summary and one fitter
summary. Travel applies once per quote. Box costs scale with drawer count.
Products within rows preserve correlations.

Each distinct depth or skill needs at most one search. With N rows, D
distinct depths and skills and K distinct thresholds, expected work is
`O(N + (D + K) log(2 + K))` under ordinary hashing and unit-cost arithmetic.
Storage is O(N).
