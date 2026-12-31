# Tiny sums with reusable row slots

This solver targets one call with at most 4,096 possible selections and 128 rows per table. Simple unrestricted sums use column totals. Products of two fields from the same table keep each pair together. Shortcuts for two filtered tables cover counts, individual fields and arithmetic across rows.

For other expressions, closures read the current rows from a shared list. Singleton rows supply fixed values. The solver builds loops from the inside out, so each comparison marks the parent row it needs. When only a child’s multiplicity matters, counting its matches replaces a loop. A zero count skips the remaining work.

Closure setup can dominate a single selection. Dense matches with complex formulas can still require evaluating every combination. No state survives the call.
