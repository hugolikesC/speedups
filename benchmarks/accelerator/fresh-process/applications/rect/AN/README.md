# Bus capacity by departure delay

A dispatcher tracks departures and passenger places offered at a bus
interchange. Each row gives seconds early or late and nominal vehicle
capacity, in scheduled departure order. Negative delays mean early departures.

Morning and afternoon peaks bring larger buses, shorter intervals and
longer typical delays. Each delay carries forward part of the preceding
delay, with random variation and occasional disruptions.

Reports advance through the timetable and cover the preceding four hours
including the current departure. Each report counts departures and sums
capacity within a delay band. Bands are sampled without replacement per window.
Crossed or equal cutoffs select nothing. The model omits cancellations,
passenger loads and differences between routes.
