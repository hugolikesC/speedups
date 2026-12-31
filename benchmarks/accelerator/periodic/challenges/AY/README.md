# Losing a direction inside a repeating schedule

A singular step sends two different inputs to the same output. A solver that moves a partial period by inverting that step can lose the answer. Even a dense matrix with no zero coefficients can discard a direction.

These schedules stop before, at and after projections. Two partial projections can erase the whole input together. A pipeline can retain one old field for several periods. Clearing a field still lets other rows read its old value on that tick.

The checks exhibit a discarded direction for each schedule and compare simultaneous simulation with eight independently calculated answers.
