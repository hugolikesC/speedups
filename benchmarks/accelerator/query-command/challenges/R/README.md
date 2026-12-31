# Repeated thresholds in inventory and billing totals

A closing balance includes every movement dated on or before the cutoff. A late fee can instead apply only after a deadline. Sorting either table for a cumulative sum must preserve repeated physical rows and put the entire tied group on the correct side of the boundary.

The eight synthetic examples test both comparison directions. They include a refund total exactly at the signed 64-bit minimum, a charge one unit below it and a capacity total one unit above the maximum. Opposing adjustments can leave a small answer after much larger intermediate sums. Expanding a squared price difference can also produce large terms that cancel.

The comments in `stress.py` derive each answer by counting matches and contributions. Run `python3 -IBS -bb check.py` to validate the grammar and independently sum every qualifying combination with Python integers.
