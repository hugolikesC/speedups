# Repeated starts in opposite query orders

Two batches visit the same branching route in opposite orders. Discovering the main path first creates different joins from starting at a twig. Reversing the queries must reverse every answer, including duplicates. Several starts have different horizons, so caching a final answer by start alone is unsafe.

Short walks provide a cheap direct comparison. A signed self-loop produces a large negative total. A marked tail enters a cycle after 4,097 steps. Arrival leaves the entry state’s cost unpaid until the next step. Other cases cover zero net cost around a cycle, disconnected cycles with opposite totals and branches merging into shared ancestors.

The reference records each distinct start’s path until its first repeated state. Whole turns add their signed cost. The checker independently doubles transitions and costs in reverse query order and replays short requests literally.
