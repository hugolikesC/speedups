# Stock choices per return station

Each ticket specifies a brake fitting and a lubricant grade. Summarize the two branches independently. Each fitting needs a count of product and lot pairs and a sum of their weight products.

When a catalogue has at most as many rows as its lot table, build a product code index. Check uniqueness by comparing the index size with the catalogue length. If unique, route each lot straight to its fitting. Otherwise aggregate lots by product code and apply each summary once per catalogue row. A smaller lot table goes directly through this second path.

Multiply branch counts for each ticket. Multiply the two weight sums by the ticket weight and accumulate by station. Keep positive counts even when totals cancel. The index check adds work on duplicate codes. This solver requires the five fixed tables and joins.
