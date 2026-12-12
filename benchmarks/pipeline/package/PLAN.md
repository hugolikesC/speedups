# Retest on installable code

Revisit all 22 program streams in the [matched comparison](../matched/PLAN.md).
The clock includes creating calculators and writers, applying edits, rendering
the initial and all later replies, retaining answers and releasing the engine.
Program descriptions and incoming edits are prepared beforehand. Each result
must match the original output in full. Check the first reply separately.
Reuse the balanced eight-round order after excluding one warm pass. Keep
the same seeds and CPython 3.13 and 3.15, with no fresh selection.

| Method | Calculator | Writer |
|---|---|---|
| Original | Hand-written | Original app |
| Fast | Hand-written | Original with cycle checks disabled for J to Q |
| Whole | Hand-written | Ordered scalar rows in one standard JSON call |
| Fragments | Hand-written | Research writer from the original trial |
| Checked | Hand-written | FixedRows.encode |
| Trusted | Hand-written | FixedRows.encode_trusted |
| Graph | Packaged EditGraph | FixedRows.encode |
| GraphTrust | Packaged EditGraph | FixedRows.encode_trusted |

For a demanding comparison use the lowest per-stream median among Original,
Fast and Whole. Also show all eight costs. Checked validates input types
and ranges on new tuples. The Trusted paths assume those invariants. The
graph receives a predeclared program and integer input keys. Include the
runtime cost of checking its edit indices. Report totals, wins and losses,
including when one-time work or a new stream is slow. These same inputs
have informed design decisions. Treat this as a transfer to the package
and a sensitivity check on validation.
