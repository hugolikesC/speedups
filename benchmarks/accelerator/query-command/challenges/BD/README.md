# Wide intermediate sums in inventory reports

Stock reversals leave 105 units after a running total above 2^64. Three factors of 524288 give 2^57 per entry. A net 64 such entries reach 2^63. Regional blocks, cutoff readings, excluded depots and tile schedules target both signed 64-bit endpoints and the first integer beyond each.

An audit pairs receipts with dispatches. Each pair cancels its volume and leaves a small correction. Summing either side separately can exceed 64 bits before subtraction. Two identical audit rows repeat every eligible pairing.

Scaled impressions produce a negative total beyond signed 128-bit range. An empty destinations table eliminates all supply contributions.

The checker interprets each comprehension in clause order. It counts duplicate rows separately, records the largest absolute running total and compares the final answer with the count-based derivation.
