# One scalar sum over related tables

Call `solve(tables, edges, expr)` to sum an integer expression over matching row selections. Each physical duplicate contributes separately.

The grouped BO engine always keeps a match count. This version requests only the sums needed by the expression. For a parent value `x` times a child measurement `a`, one child sum suffices. Adding those values instead also requires the child count to scale `x`. Entirely unused branches still supply multiplicities.

Equal join columns share a symbol. Expansion combines signed terms, and proportional child formulas share a result. Fields of one row stay together. Given a parent row, sibling choices are independent, so multiplying their summaries covers every combination. Equality uses dictionaries. Ordered comparisons accumulate sums at key boundaries. Excluding a key can expose a nonzero contribution even when the total vanishes.

The root sums columns directly without forming or sorting output groups. Planning can dominate small inputs. Many distinct keys and wide summaries can consume substantial memory.

Run `python3 -IBS -bb check.py` for exhaustive small checks and analytical large cases.
