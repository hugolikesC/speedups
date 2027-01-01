# Remainders in ordinary Python

[Plan](PLAN.md) · [Applications](applications) · [Compatibility cases](cases) · [Report](../expressions/RESULTS.md) · [Full tables](../expressions/TABLES.md) · [Raw timings](../expressions/measurements)

The calculations use a remainder in either a charge or a comparison. The first twelve applications in the [shared order](../expressions/check_forms.py) use the charge form. The remaining twelve use comparisons. These problems were chosen for the proposed arithmetic. The [varied application check](../expressions/BROADER.md) has a different purpose and is reported separately.

At a million terms the plain loops took 1.37× to 1.47× as long as the wrapper in a fresh interpreter without saved bytecode. With saved bytecode the ratio was 1.91× to 2.08×. The ordinary loop won on the tiny mix. The [guide](../../../../docs/loops.md) explains the limitations and how to check individual arguments.
