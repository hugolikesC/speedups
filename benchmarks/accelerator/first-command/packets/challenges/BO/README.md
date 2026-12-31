# Spaces and line endings in mixed batches

Run `python3 -IBS -bb check.py` to verify the fixtures without launching a command under test.

Two batches use all four operations in opposite orders. Both put ASCII spaces around JSON arrays. One ends in CRLF and the other ends in spaces after its final bracket. A single walk with no queries places 32 KiB of spaces between tokens. Another batch fills all 128 lines with triangular sums in a fixed permutation.

The checker enumerates the small sums, applies each matrix to the previous state and charges walks on departure. For one quadrillion steps on a self-loop, multiplying the cost by the step count suffices.

A line containing only spaces and a quoted space where an empty string belongs test different parsing mistakes. A second JSON value and a 129th request each require discarding all earlier replies.
