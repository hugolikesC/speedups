# Bookshop credit totals

This solver fixes the five CO tables, their join columns and the shop label. It groups contributor credits by title and shipment postings by batch. Both summaries keep a count and a signed total, so cancellation preserves matches.

Each edition inherits its title count and scales the points by its weight. The first pass records every edition key, even for unmatched titles. Equal dictionary and table sizes prove uniqueness. Any duplicate triggers a second pass adding contributions for each key.

Consecutive lines for one order accumulate in local variables. A returning order resumes its saved totals. Each order row independently pairs every line contribution with every posting in its batch, so counts multiply and the signed totals multiply with the order weight.

Shuffled lines can require more dictionary updates. Memory grows with distinct keys. Only the final shop labels require sorting.
