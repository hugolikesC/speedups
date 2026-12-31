# Catering bids by service zone

The solver uses application R’s fixed six tables, join columns and bid label. It indexes the smaller of menus and crews by vendor. Each matching row on the other side adds the indexed count and its own weight times the indexed weight sum. A single dictionary holds both the original and combined statistics.

Gate appointments accumulate by slot. Each shift connects one slot to one stall. Its contribution combines all matching appointments with all kits at that stall. Once the vendor and stall are fixed by a bid, their choices are independent. Multiplying their counts and their respective weighted sums therefore covers every combination exactly once.

The bid supplies the zone directly. Zero scores retain their counts. Sparse keys need no range checks, though dictionary allocation can dominate small inputs. Only the final zones require sorting.
