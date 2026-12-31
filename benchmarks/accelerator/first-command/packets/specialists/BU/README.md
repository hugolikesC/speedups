# Town bus dispatch calculations

This solver assumes the four fixed dispatch board formulas. Tariffs are unique and numbered consecutively from one in table order, so each duty needs one indexed lookup. Each ordered triple of increasing stop numbers identifies one dwell event between an origin and destination. Adding one leg per journey gives the leg count.

The first edge back to zero closes the circuit. Higher numbered calls form a single depot approach. One prefix sum covers both sections. Subtract the starting prefix, account for any approach and add whole circuit costs plus the final prefix. Setup can outweigh a single short trip.

Short dispatches rotate a queue directly. When each bus always gets the same adjustment, its departures form an arithmetic progression. Otherwise a block restoring queue order and traffic phase adds a fixed deviation to each bus. Each bus departs equally often per block, so successive block totals also form an arithmetic progression.
