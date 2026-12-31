# Summing lamp package sizes without building the catalogue

This specialist assumes the catalogue's fixed columns. Fitting codes and finish families must match. A scene fits when its limit equals or exceeds the shade diameter. All fields can be signed integers. Repeated rows count separately.

For each finish family, store its row count and total map bytes. Each fixture contributes that count to its fitting, plus the map total and one copy of its own assets per finish. This gives a count C and total B for compatible fixture and finish pairs at each fitting.

Sort scenes from widest to narrowest and accumulate image bytes. Binary search on the reversed limits gives the number K of eligible scenes per shade, including ties. The first K scenes contribute image total I. For shade assets S, the contribution is K times (B + C times S) plus C times I. A single shade needs only a scan.

For N total rows and M scenes, expected time is O(N log(M + 2)) with ordinary dictionary costs. Extra space is O(N). Each call builds fresh summaries.
