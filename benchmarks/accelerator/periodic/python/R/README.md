# Jumping across a repeating schedule of integer updates

`advance(state, schedule, ticks)` returns the final tuple. Short runs use simultaneous updates. A full reset in the last period erases all earlier work. Otherwise the solver composes one period in order, raises that map to the required power and runs any remaining steps.

A row with one input copies, scales and shifts a previous field. When every row has at most one input, tracing dependencies reaches a reset or a cycle. Each complete lap is a scalar affine map with an exact geometric sum. Permutations with offsets use cycle prefix sums. Translations need just one multiplication and addition per field.

For coupled fields, increments and all higher differences evolve under the same linear part. A repeated increment proves a repeating sequence of increments. A zero higher difference proves polynomial continuation. After a bounded probe, unresolved cases use binary squaring.

Dense work takes cubic arithmetic per composition and logarithmically many squarings. Storage is quadratic in dimension. Large integers and unsuccessful probes add cost. Run `python3 -IBS -bb check.py` to verify.
