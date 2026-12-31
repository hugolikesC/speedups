# Bakery production totals by oven line

This solver specializes the six fixed tables, join columns and production line label of the AS bakery workload. It collapses lot records by lot number, then accumulates matches through ingredient kits, blends and recipes. Each step adds path counts and multiplies the incoming mass by the current row’s weight. Tray formats aggregate separately by capacity.

For a posting, compatible recipes and tray formats vary independently. Multiplying their counts gives the number of choices. Multiplying their weighted sums by the signed run count gives the posting’s contribution. A zero balance still counts every match.

When the possible recipe and capacity pairs number at most a quarter of the postings, the solver builds their products once. Unused pairs can waste work. Otherwise it combines summaries per posting. Dictionaries handle arbitrary signed keys and duplicate rows in any order.
