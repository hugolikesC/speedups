# One-tick spikes and gaps between observed loads

Each event includes its start and excludes its end. The two hand traces show a signed handoff and a one-tick peak inside a cancelled interval. Opposite spikes at the ends of a long timeline differ by 2³², so storing loads in 32 bits can merge them. A deep negative plateau briefly rises to two adjacent deficits.

In the constant case, two touching intervals exactly offset a continuous deduction. Intermediate loads at tied endpoints have no duration. Nested intervals visit each depth twice except at the centre. Elsewhere, a single unit separates neighbouring peaks. Alternating islands double in width, giving a geometric sum for each sign.

The checker recomputes membership between consecutive boundaries and verifies both total duration and the signed load integral.
