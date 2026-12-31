# Every row position counts

A row appearing three times offers three choices, even when every position holds the same tuple. Two independent child roles can select that same position. If both accept all three copies, the pair contributes nine choices. Every matching root group gets those choices again.

These eight cases also cover reversed joins, siblings that need the same parent row, cancellation to zero and an odd total above the exact integer range of binary64.

Run `python3 -IBS -bb check.py` to compare hand calculations with exhaustive enumeration. Reordering and copying rows preserves every answer. Removing duplicates changes all eight.
