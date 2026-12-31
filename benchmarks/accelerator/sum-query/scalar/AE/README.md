# Summing only the contributions a parent needs

BT needs row counts to distinguish an absent group from a group whose sum cancels. Both contribute zero to a scalar answer. This version skips root grouping and lets the first child result hold a signed sum. A term that ignores the child still needs its multiplicity. A zero result removes only the terms using it.

Equal join fields share an exponent. The planner combines terms with common exterior factors and shares proportional local sums. For a fixed parent row, child choices are independent. Multiplying their sums and evaluating local fields together preserves correlations and duplicate rows. Unrestricted branches reduce to scalar factors.

A single equality sum uses one dictionary. Ordered comparisons sort rows before their first alignment and use binary searches into prefix sums. Earlier cancellation can avoid later sorts. Independent literal and single column queries bypass planning.

Sorting physical rows can cost more than grouping a few distinct keys. Weak sharing can require one column per term across every parent row. Tiny inputs may spend most of their work on planning.
