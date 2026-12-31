# Passenger time across all contiguous bus trips

A bus follows a one-way corridor with one more stop than there are legs. Imagine one passenger for every possible boarding stop and later alighting stop. The total measures passenger-seconds spent aboard, from departure at boarding to arrival at the destination.

The outer loop selects the last leg of a trip. The inner loop selects any first leg up to and including that leg. Running times rise by a fixed even number of seconds per leg as the bus approaches the centre. The mean of the first and last running times is therefore exact in whole seconds. Multiply by the number of legs and add dwell time at intermediate stops.

The seed selects the starting time per leg, increase and dwell. The model ignores waiting before boarding, transfers, variable traffic and uneven passenger demand.
