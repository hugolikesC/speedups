# Walks that merge along a comb

Each tooth descends to a different point on a shared spine. The spine leads into a cycle. State numbers alternate between opposite ends of the available range, so numeric neighbours give little guidance.

One batch discovers the spine from the cycle outward. Later requests cross many earlier joins but stop before the cycle. Another gives all tips equal depth. Those paths eventually agree on the destination while retaining different charges. Five short requests need just five transitions in total, making direct walking a useful control for setup costs.

A step charges the state being left. The expected answers sum arithmetic progressions down each tooth and along the spine, then count departures from each cycle position. The checker follows actual links until the first repeat and skips whole turns. The cases include cancelling laps and totals beyond signed 64 bits in both directions.
