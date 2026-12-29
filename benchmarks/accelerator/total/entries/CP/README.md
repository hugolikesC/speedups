# Bulk lookup for shared intermediate values

Distinct tickets can lead to the same tray label. Each stage samples both
ends and regularly spaced positions. Distinct samples take the direct path.
A count verifies apparent uniformity. Moderate repetition prompts a full
index.

When a few keys dominate the sample, compute their answers and ask itemgetter
to reconstruct the whole ordered tuple. Success proves coverage without
building a full index first. On a miss, set difference finds every missing
key. Evaluate only those and retry. Even disjoint ticket groups can share
trays, so a repair also reuses known tray answers. Storage is linear.

This favors small recurring sets with expensive conversions. A late miss
can force two nearly complete gathers. For 4096 distinct tickets, give each
of the 190 sampled positions a different tray and assign the other 3906 to
one more tray. The direct path formats 4096 labels for just 191 trays.
