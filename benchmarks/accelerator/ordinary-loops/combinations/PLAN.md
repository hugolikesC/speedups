# What the earlier programs combined

The [varied programs](../field/PLAN.md) were written before the changes studied here. In the first comparison none used a shortcut. Six of them suggested ways of combining operations the library already knows how to perform. They are now development inputs. Keep their results and those of entirely new programs separate.

1. **Changing dimensions**. Several counters move by fixed amounts. Charge a polynomial cost on their current values. Permit a constant calculation before the loop and a linear transformation of the accumulated total afterward.
2. **Whole quantities**. A running value is divided into whole units. Price the final number of units once. Use signed inputs to distinguish floor division from truncation.
3. **Cyclic schedules**. Two counters change at different fixed intervals and wrap to zero. Count equal or unequal readings over a specified time. Avoid visiting individual seconds when the whole schedule repeats.
4. **Changes along a route**. A charge depends on both the previous and next stop. Determine each transition's cost before jumping over repeated cycles.
5. **Printed serials**. Sum per-digit charges over a consecutive range using standard decimal notation, with a zero digit for the number zero. Respect the difference from a loop that stops as soon as the remaining number is zero.
6. **Changing capacity**. A repeating table of requests meets a daily cap. The cap changes during the run. Count full cycles and both partial intervals.

## What to measure

Use four problem-specific examples per family. Test multiple small sizes against independent calculations and compare each enormous accepted result with a separate tailored solution. Leave unsupported calls on the ordinary Python path. Check changed input tables, changed built-ins, argument binding, out-of-range indices and exceptional cases. Keep all examples, including anything that fails to qualify.

Repeat the 24 original varied programs at 64 and 100,000 positions. Compare the plain program, the prior reader and the new one in a running interpreter with imports ready. Also compare actual launches on the new targeted examples at 8 and 200,000 terms. Charge for a new analysis on every call and include input, output and interpreter overhead on launch. A separate comparison should show the additional cost of declining a shortcut. Include the cost of verifying plain integer inputs, even if only a few entries affect a given result.

Use two seeds, three shuffled blocks per job and opposite order on the second pass. Use both CPython 3.13 and 3.15. Aggregate by dividing sums of per-job medians at a fixed interpreter, size and boundary. Call an improvement a gain only if the ratio reaches 1.10 before rounding in both passes. Record individual wins, ties, losses and worst cases. Do not infer general coverage from the targeted or previously seen programs.
