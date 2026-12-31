# Filters that reach past the previous loop

Each example compares a new row with an earlier row across at least one intervening loop. The eight sums cover all six comparison operators. Some filters share a parent, while others depend on separate branches. The longest comparison connects the eighth row to the first.

Every matching combination contributes once, including duplicate rows. The exclusion example counts combinations. Others sum signed contributions, including one total beyond signed 64-bit range. A failed comparison and an empty intervening table give zero for different reasons.

Run `python3 -IBS -bb check.py` to compare syntax trees and verify all eight hand calculations.
