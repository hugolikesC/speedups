# Do longer documents have more headings across folders?

For every ordered pair from `sections` and `sections2` in different direct folders, multiply the heading count difference by the line count difference. Sum these products in headings times lines. A longer document with more headings contributes positively, one with fewer contributes negatively, and ties contribute zero. Large differences carry more weight. This unnormalized total depends on collection size.

The specialist groups the smaller table by folder, recording row count, total headings, total lines and the sum of their products within each row. For each opposite row it subtracts that folder’s statistics from the global totals and expands the product of differences. When both bindings share one table, it subtracts within-folder contributions once per folder and counts both pair orders.
