# A lighting calculation with a quintillion choices

A stage fades from one lighting preset to another. Four banks of lights can use different sets of fixtures. Suppose a designer wants the total energy across every transition and equipment choice, perhaps to find the mean by dividing once at the end.

The [example](applications/BU/README.md) has 8,192 opening presets, 4,096 closing presets and four equipment lists with 683, 512, 342 and 256 choices. The input contains 14,081 rows. Picking one from each list gives 1,027,322,092,342,738,944 combinations. Our selected Python function computed the exact total in 1.043 and 1.194 milliseconds in two passes on one Mac.

That is a count of possible selections. We did not measure an exhaustive loop through a quintillion transitions. The most useful alternative we tested on that example also avoids the loop, and came within two percent of our selection on both passes.

## Multiply the right things

Imagine two frames with widths 2 and 4 and heights 3 and 5. The total area is 2 × 3 + 4 × 5, or 26. Multiplying the sum of the widths by the sum of the heights would give 48. It would invent two frames by pairing a width with the other frame’s height.

Now suppose every frame is available with every finish. The finishes cost 7 and 11 per unit area. We can multiply the total area by the sum of the two prices because each price applies to both frames. The total for making one of each is 26 × 18, or 468.

The program distributes a polynomial into terms. Within a term it first groups the fields that refer to the same row. It adds those local products over the rows in that table. It can multiply the resulting sums across independent tables, including a factor for the number of choices in any unused table. Expanding an expression can itself become expensive, so the input contract limits its size.

## Compare with a shortcut that already works

The [reference](model.py) implements that reasoning and saves repeated sums. We compared 24 alternatives on 24 applications, selected the one with the lowest sum of medians, and kept its closest rival. Then we opened another 24 generators with different formulas. Each ran at three sizes.

On the 72 reserved jobs, the selected solver was 11.90× and 11.74× as fast as the reference. It won 71 jobs in one pass and 72 in the other. The program combines equal terms early and can discard work as soon as terms cancel. It also takes advantage of efficient integer operations on whole columns.

The runner-up shares partial products. If a row contributes both a × b × c and a × b × d, that method can compute a × b once. It took 95.4% and 97.1% of the selected solver’s total time on the reserved jobs. That small reversal matters. Our [original target](README.md) required the selected solver to at least match the runner-up in addition to beating the reference. It missed.

A familiar formula lets someone derive a specialized solution in advance. We included one for every initial application. The general selection had a lower total time on that set with Python 3.13 and a higher one with Python 3.15. Reading the totals alone can hide many small jobs where a few extra steps to interpret the formula dominate.

## When to use it

The timing starts with ordinary Python tuples and a formula. It includes planning and reading the rows through the final integer. Each call starts without a saved plan. Python is already running and input preparation, imports and answer checks fall outside the timer. These results do not give the cost of starting an interpreter.

A direct loop can be simpler and faster for small lists. On the 24 smallest reserved jobs, exhaustive evaluation won 20 individual comparisons in each pass. Hand-written formulas also won most of the familiar comparisons. Use the [per-job results](RESULTS.md) to see which sizes and formulas benefited. This method assumes independent row choices and exact integers. Rounding each combination separately would change the question.
