# Weighted range queries with aligned blocks

Identical requests share an answer. Empty windows and reversed key ranges return zeros. The solver scans light batches directly. Heavier batches with one key range use running counts and weights. A shared position window or already sorted keys allow a single sorted index.

Otherwise the solver counts how many whole blocks the requests could use at widths of 64, 512 and 4096 rows. It builds a level only when that count reaches one per sixteen rows in the span from earliest start to latest end.

Each query scans its partial ends and covers the rest with disjoint blocks. Within each block, two binary searches locate both bounds before any equal keys. Subtracting indices gives the count and subtracting cumulative weights gives the sum, including negative weights.

Storage is linear in rows and requests. The thresholds are heuristics. A few heavily queried blocks can trigger sorting across a much wider span.
