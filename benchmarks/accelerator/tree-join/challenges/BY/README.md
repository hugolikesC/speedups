# Opposite weights in duplicate leaves

Two copies with opposite weights contribute two choices even when their weighted sum vanishes. Removing the pair changes counts and can erase a valid group. Unequal copies leave a signed remainder. One case distinguishes a missing match from both cancellation and an actual zero weight. Another uses identical sibling tables with different join columns, so sharing summaries by table alone gives incorrect results.

Cancellation can also occur below a branch or across root rows in one group. Large opposing products expose rounding in floating point. Nine leaves combine 19,683 choices. The checker enumerates every case in both row orders against hand calculations.
