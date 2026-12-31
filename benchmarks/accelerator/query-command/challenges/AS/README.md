# Margin adjustments with one sales channel removed

Each scenario excludes one channel and gives a repetition count. A sale records channel, quantity, unit price and unit cost in cents. Each tier adds a signed rate in parts per million when quantity strictly exceeds its threshold. The remaining scenario and tier fields identify records. The result sums adjustments in millionths of a cent before rounding. Duplicate sales and tiers count separately.

One shortcut subtracts the excluded channel from the total. With quantity, margin and effective rate each equal to 524288, one lot contributes 2⁵⁷. Sixty-four lots reach 2⁶³. Both operands can fit signed 64 bits while their difference overflows in either direction. Conversely, removing a channel worth 2⁶⁴ can leave just one unit.

The checker visits individual combinations, separating revenue from expense. It also checks opposite reports, a one-cent margin and an empty schedule.
