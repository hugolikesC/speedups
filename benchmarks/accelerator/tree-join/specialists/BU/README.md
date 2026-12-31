# Nursery sowing options by bay

This solver assumes application D's five tables, four fixed joins and bay grouping. For each lot serial, sum the slot capacities and count the slots. Each seed lot contributes that count and its weight times the capacity sum to its variety. Apply the same calculation to trays and washes by pool. Duplicate lots contribute independently.

For each order, seed and tray choices are independent. Multiply their counts, then multiply their weighted sums by each other and the order priority. Accumulate by bay. Only a zero count removes a bay.

Each inventory first tries arrays bounded by its lot count. The order pass budgets one cell per order. Explicit negative checks and Python index bounds protect every lookup. An outlier restarts the affected pass with dictionaries, reusing completed inventory summaries. Late outliers can cost a second scan.
