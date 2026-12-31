# When zero still counts

A group exists whenever at least one complete choice of rows matches every edge. Its weight may vanish because a factor is zero or because signed products cancel.

Two cases change only one key in the last table. One has no answer. The other has two matches for label zero, although every weight is zero. Another case gives two root rows the same label. Each matches a different sibling, so neither contributes. In the deepest chain, duplicate rows yield 4,096 matches with zero total.

Run `python3 -IBS -bb check.py` to compare all eight expected answers with exhaustive enumeration.
