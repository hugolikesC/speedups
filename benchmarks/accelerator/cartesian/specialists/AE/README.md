# Makeup water from four sums per table

This specialist accepts the fixed BD formula without inspecting the expression argument. Table zero contains outlet count, nominal flow, slope and lag. Table one contains valve duration, startup time, regulator step and recovered parts per thousand.

For a tray, let F equal outlet count times nominal flow, G equal outlet count times slope and L equal lag. For a pulse, let T equal duration minus startup, S equal the step and W equal 1000 minus recovery. The required contribution in nanolitres is (F + GS)(T − L)W.

Expanding gives four products. Sum F, G, FL and GL across trays. Pair these sums respectively with sums of TW, STW, W and SW across pulses. Add the first two products and subtract the last two. This works because every tray receives every pulse. Multiplying within each row preserves correlations.

Each table needs one pass. Repeated rows count separately, empty inputs give zero and any unused trailing tables multiply the result by their lengths.
