# Forecasting warehouse carts with a bounded approach

Every cart reaches a circuit within seven spur legs and eight aisle legs.
Shorter forecasts take direct steps. For forecasts of 15 steps or more,
follow each new path until it reaches a known scanner or repeats. A repeat
identifies a circuit. Store its scanners in travel order and its signed
drift prefix sums P, starting at zero.

Suppose d approach steps cost D seconds and reach circuit position j.
Store phase j − d and adjustment D − P[j]. Working backwards along a feeder
subtracts one from the successor’s phase and adds the departure cost to
its adjustment. Merging paths therefore share their remaining work.

Divide steps plus phase by the circuit length. The remainder identifies
the final scanner. Add the adjustment, whole laps times the lap total
and the prefix at that remainder to recover drift.

Each scanner needs indexing at most once per call. Sparse requests use
a dictionary. Longer approaches would invalidate the cutoff.
