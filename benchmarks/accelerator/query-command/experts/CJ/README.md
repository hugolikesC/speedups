# Bytes saved by sharing a directory link index

Sending one link index per folder saves d − 1 copies for a folder containing d documents. Each page needs three four-byte words for its identifier and list lengths, plus a word for each incoming and outgoing link.

Every folder pairs with every page, so the sum of pairwise products equals the product of two sums. Solve counts excess copies on the left, then totals index bytes on the right. A zero copy count skips the second scan. Duplicate rows contribute separately. The work is linear in the combined row count and auxiliary space is constant.

With at most 16,384 rows per table, the absolute copy count is bounded by 16,384 × 1,000,001, below 2³⁴. The absolute byte count is bounded by 65,536 × 2,000,003, below 2³⁷. These bounds cover partial sums. Multiplication fits signed 64-bit arithmetic if the absolute copy count is at most 2²⁶ or the absolute byte count is at most 2²⁹. Otherwise Solve multiplies with arbitrary precision.
