# Counting mass and travel on a pallet shuttle

Each eight-leg trip restores the three starting coordinates. Both crossings cover the same absolute bridge and trolley spans. Each also covers the pickup rise plus the destination drop on the hoist.

For every complete trip, add the planned loaded mass and the bare frame mass to the crossing total. Their difference gives the delivered kilograms. If at least one trip finished, correct both sums once by the difference between measured and planned starting masses. The final pickup restores the planned mass.

At most seven moves remain. Charge each axis at departure, then change the suspended mass after release. This preserves the measured load even when the journey ends before the first pickup of a replacement pallet.

The generated bounds keep total crossing mass below 6×10¹⁶ kilograms. The three kilogram-centimetre totals can exceed signed 64 bits. Each multiplication checks the remaining capacity after earlier charges and uses arbitrary precision when necessary. Work and storage are bounded independently of the tick count.
