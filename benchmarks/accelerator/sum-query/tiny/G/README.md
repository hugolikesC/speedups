# Pruning small sums

Use `solve(tables, edges, expr)` for one exact integer sum over at most 4,096 combinations before filtering, with at most 128 rows per table. Empty inputs and failed joins contribute zero.

The traversal visits parents before children. It checks each comparison as soon as both rows are available. Each surviving prefix repeats its referenced rows once per matching suffix. This keeps the columns aligned and preserves duplicate rows without building a tuple per selection.

Independent tables enter after filtering. An unused independent table contributes just its length. A single match uses scalar arithmetic. Multiple matches feed aligned columns through Python’s built-in map and arithmetic operators.

Selective predicates can cut off entire branches. Dense matches can repeat scans and store many row references. Large formulas can make stream setup expensive.

Run `python3 -IBS -bb check.py` for independent comparisons.
