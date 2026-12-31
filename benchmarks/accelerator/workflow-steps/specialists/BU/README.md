# Paper use after a carton forecast

Each packaging station stores a repeating pallet followed by up to three repacking lists. Within a list, consecutive state numbers follow one another. Its final carton returns to the pallet start or to a carton in an earlier list at that station.

For many forecasts, build a prefix sum P of signed paper costs. Begin with a provisional endpoint equal to the start plus the requested steps. Crossing a list boundary from exclusive end e to carton r subtracts e − r from that endpoint and adds P[e] − P[r] to the cost adjustment. These terms restore exactly the costs missing from the shifted prefix difference.

Earlier lists already have their adjustments, so one forward pass combines them. Once the walk reaches the pallet, division gives whole turns and the final offset. Shorter walks cross at most three return links.

Tiny forecasts use direct steps. Sparse batches trace at most 156 distinct cartons per consecutive group of identical starts and multiply complete turns.
