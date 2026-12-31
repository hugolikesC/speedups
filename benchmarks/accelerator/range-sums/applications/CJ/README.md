# Distance spread in a bicycle gearing table

A rider compares front chainrings on the same bicycle with a 15-tooth rear sprocket. Each table row gives distances for one pedalling cadence in revolutions per minute. The seed chooses the wheel rollout in millimetres, the spacing between chainring tooth counts, and the starting cadence and increment.

Over 15 minutes, the crank turns 15 times the cadence. Dividing by the rear tooth count cancels that factor exactly. The distance gap in millimetres equals wheel rollout times cadence times the difference in front teeth.

For each cadence, compare each larger ring with every smaller ring once. The total is the numerator of the mean distance gap across comparisons. Fewer than two rings give zero. The model assumes continuous pedalling without slip. Very large tables are mathematical stress cases beyond practical gearing ranges.
