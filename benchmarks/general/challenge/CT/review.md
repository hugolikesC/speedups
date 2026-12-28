# Batch pricing with exact rational queries

The pricing method transfers to fixed feasible plans with a base cost and a bounded integer unit count. The tie rule matters. When cost ties, choose fewer units. Return every quote in input order, including duplicates.

The competitor packs the objective at a rational fee p/q into one integer. With B one larger than the maximum unit count, minimize
`(q * base + p * units) * B + units`. Addition and comparison suffice inside each dynamic program. Integer division and remainder recover the cost numerator and count, including for negative costs.

Two winning lines meet at a rational price. One query there either finds a strictly intermediate winning slope or certifies both lines over the interval by linearity. Adjacent integer slopes need no query. The code walks these lines in order and rounds switch points upward, selecting the last switch at a tie. It can discover winners between requested prices. It limits discovery to the request count before falling back to the distinct integer fees.

**The strongest limitation is problem structure.** Disjoint bookings need only sorted rewards and cumulative sums. Every reward strictly above the fee contributes independently. A changing optimum at every price can therefore require zero dynamic program runs. For a nonnegative tree of depth at most two, taking the root leaves independent choices between each junction and all its leaves. Each choice switches at most once. Skipping the root forces its children. Both shortcuts include recognition and setup. Deeper trees or negative site costs use the general solver.

Across both seeds the submitted search used 21 scalar solves for 288 route quotes and 21 for 288 overlapping booking quotes. The rational search used 14 for each batch pair. For 98 disjoint quotes the generic rational search needed 192 solves against 98 submitted. The competitor detects disjointness before discovery and uses no scalar solves there. Counts alone do not establish elapsed performance.

Run `python3 -B check.py /path/to/trial.py` with the reviewed pricing trial. The printed counts compare both searches before the competitor's structural shortcuts.
