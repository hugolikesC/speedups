# Forecasting warehouse cart drift

A hall contains at most 143 scanners plus 15 left over. Its circuit has at most 94 stops. A launch spur and aisle add at most seven and eight steps. These bounds allow a fixed walk of 109 distinct scanners. Longer routes would require different storage.

Very short trips need no index. Otherwise, trace unseen scanners until reaching a known route or closing a circuit. Store the circuit in travel order and propagate its coordinates backwards through the feeder.

For entry at position p after d steps, store p minus d and the feeder cost minus the prefix cost at p. Add the position adjustment to the trip length and divide by the period. Whole laps, the stored cost adjustment and the final prefix give the drift. Trips ending before entry use direct steps.

Work and storage are linear in scanners and queries. Large signed totals use independent arbitrary precision integers.
