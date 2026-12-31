# Exact controls for rotating counters

| Case | Expected final state in input order |
| --- | --- |
| oldreading | (21, 8, -3, -6) |
| pending | (-7, 11, 5, -7, -4) |
| upperedge | (8229, 13742, 5701, 9223372036854775807) |
| loweredge | (4463, 5537, 5000, -9223372036854775808) |
| backlog | (17, 108, -45, 26666666666666630, 13333333333333304000000000000022) |
| drift | (80000333333333253374, 80000333333333253267, 80000333333333253356) |
| signedscan | (18, 113, -61, 15555555555555960) |
| tworotors | (-1000000, 135, 999999, 0, 1, 133, 999989) |

The first two controls use short hand calculations. In oldreading the two
differences telescope to 8 − 21. In pending the register discards 17,
posts 5, rotates, then posts −7 before the next rotation.

Upperedge adds 27,672 per triple and a final 5,701 to the initial 378.
Loweredge subtracts 30,000 per reverse triple and another 20,000 from
−5,808. These totals reach the two endpoints of signed 64-bit arithmetic.

Backlog adds 80 to the count per triple. Its area sums the three prior
counts, with offsets 0, 108 and 63 from each opening count, followed by
two remaining readings. This produces quadratic growth.

Drift and signedscan rotate every third step. After nine steps each drift
counter gains 720,003. The signed scan weights sum to two per counter.
Seven remaining steps contribute four times the first reading minus the
second plus twice the third. In tworotors the opposite rotations have equal
three-step sums, so only one difference remains. All other growth is at
most linear.
