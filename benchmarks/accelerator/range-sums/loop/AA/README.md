# Spacing of three ticket checks

A printer numbers tickets across a sheet, then cuts each column into a roll. Consecutive serials on one roll differ by the column count. For three tickets in roll order, compare the two serial gaps and square their difference. The sum over all triples, in squared serial units, is the numerator of the mean score for a uniform sample without replacement.

Let `u` and `v` count skipped tickets in the two gaps. The score is `(u-v)²` times the squared column count. Across triples, marking one skipped ticket in the first gap gives `C(n,4)` choices. Marking two in that gap or one in each gives `C(n,5)` choices per pattern. Expanding the square and using symmetry gives `2 C(n,4) + 2 C(n,5)`, or `2 C(n+1,5)`, before scaling.

This calculation assumes constant spacing and no missing tickets. A roll shorter than three tickets contributes zero.
