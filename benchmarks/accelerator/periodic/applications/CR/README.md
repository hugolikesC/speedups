# Tracking two colours of recycled granules

A panel line blends light and dark granules. The first five counters hold grams in the light hopper, dark hopper, mixer and receiver, then cumulative grams bagged. The sixth tracks cumulative colour imbalance. The seventh adds both hopper weights at the start of each tick, measuring waiting inventory in gram-ticks.

Each tick lasts one control interval. Both feeders deliver a bulk dose. The next tick trims both weights and drains the previous mix into the receiver. The third empties the light hopper, finishes the dark dose and bags the receiver contents. The fourth transfers dark granules and preloads light. Before that transfer, imbalance increases by the target light-to-dark ratio times dark grams minus light grams in the mixer.

Resets clear opening stock from the equipment within two cycles. Fixed doses then give constant increments per cycle, so totals grow linearly. The model assumes lossless transfers and fixed calibration.
