# Counting pitches on two-stop cart trips

Every pair pays the time for visiting the first two entrances, including both handoffs. For three entrances in increasing order, the first adds one pitch before pickup on the trip visiting the other two. The middle entrance adds one pitch between pickups on the trip visiting the outer two. Both pitches also lengthen the return trip. Each extra pitch belongs to exactly one such triple.

The total is the pair count times the base charge plus the triple count times the combined extra charge. Factoring gives a fixed number of integer operations. Through 65,536 entrances even the numerator fits signed 64 bits. Larger cases cancel six before multiplication. The generator’s rates are multiples of ten, making the charge factor even.

For up to a trillion entrances the answer fits 132 bits. The solver preserves both product halves and all carries on 64-bit systems and uses big integer multiplication on 32-bit systems.
