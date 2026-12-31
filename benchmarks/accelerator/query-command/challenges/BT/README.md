# Exact totals at machine integer boundaries

These eight synthetic queries use powers of two to put products and running totals on either side of signed integer limits. Two identical credits reach 2 to the power 63 before a unit debit brings the result back into range. A refund starts below the signed minimum and three credits bring it exactly to that minimum.

Strict cutoffs and matching codes select totals just outside each boundary. Duplicate rows then give eight matching triples whose sum reaches 2 to the power 127. A negative product goes further.

In the calibration query, subtracting a square from a product of conjugate factors leaves only the negative square of a small correction. The last query has no complete matches because its permit table is empty.

Each expected value follows from counting matches and simplifying its arithmetic. The checker independently enumerates combinations and computes each selected term with Python integers.
