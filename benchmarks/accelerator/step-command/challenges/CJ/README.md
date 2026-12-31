# Eight affine counter controls

All initial coordinates are nonzero. The checks use exact homogeneous matrices and compare short prefixes with simultaneous literal updates. Every product and partial sum in the powering check stays within 4,096 bits.

## Short runs

* **openbatch** stops before the reset. The first update gives (−24, 9, 110) and the second gives (2, −20, 135).
* **quarterturn** returns the first two coordinates to their starting values after four turns. The last two then read 99 and 613. One more turn gives (41, 87, 76, 802).

## Signed limits

* **upperedge** starts at (173291, −926701). Each pair adds (18447, −23). The last swap adds the remaining distance to 2⁶³ − 1.
* **loweredge** deducts the integers from 65536 through 2³² inclusive. Their sum is 2⁶³ + 32768, leaving exactly −2⁶³.

## Long runs

* **stackedtotals** shifts each contribution down k levels with weight (−2)ᵏ. The initial contribution has binomial factor C(t,k). The repeated offset has factor C(t,k+1). Sixteen levels bound the degree.
* **settlement** posts three times the opening units plus 23 and the previous carry. Units rise by three per period. Only the first posting uses 1234. Later postings use −17. The final two steps post without resetting.
* **balancedrates** adds a common multiple of the second difference. Both starting values and increments have zero second difference, so each field follows its own linear drift.
* **rotatingbins** visits all five positions in all sixteen phases every 80 ticks. A full cycle adds 72 times the bin sum minus 1800. The remaining contributions use the original bin positions shifted by the tick number.
