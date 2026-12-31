# Switching operations after a repeated request

Every batch opens with identical requests. The first different line changes the operation. A processor that collapses repeated answers or reuses a previous command can lose an output or produce the wrong shape.

Two batches exercise all four operations. One revisits a scheduled update after repeated walks and two scalar calculations. The other switches from inclusive to strict comparison and varies the range length. A separate batch distinguishes a flat state from a single walk result containing the same numbers. Another repeats an empty sum 127 times before switching to a walk in the last slot.

The invalid batches cover an unknown operation, an invalid successor index, missing data and trailing garbage. Two faults occur last. The checker isolates each error and verifies the remaining requests. It reconstructs the hand answers using direct arithmetic and recorded walk prefixes.
