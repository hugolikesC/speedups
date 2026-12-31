# Cartons on a shipping dock

A dispatch supervisor tracks throughput and dock occupancy in 15-minute slots.
At the start of a reporting period, one batch is loading and another is staged.
Both occupy the dock for the full slot. At the boundary, the loading batch
ships, the staged batch starts loading and the packing line delivers a new
batch. The line alternates large and small waves. Either can arrive first.

The first four fields count cartons in the two current batches and the next
two arrivals. The last two accumulate shipped cartons and carton-minutes on
the dock. Both totals start at zero. The model assumes punctual departures,
enough space and a repeating supply schedule. It omits delays and partial loads.

The batch fields only copy values. Neither total feeds back into the schedule.
After t slots each coefficient is bounded by 1 + 30t, which fits in 55 bits
through 10^15 slots. The checks derive both totals from cumulative departures.
