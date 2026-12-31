# Measuring load durations with ordered endpoints

A start adds its weight and an end removes it. The running load therefore applies to the entire gap before the next boundary. Changes at the same time contribute no intermediate duration, even when they cancel.

When the horizon is at most twice the event count, a difference array combines changes directly. Otherwise the solver checks start order and sorts only if needed. Disjoint intervals contribute their lengths directly, leaving the unused time at zero. Overlapping intervals require a merge. The same sequence supplies both streams when ends are also ordered.

A dictionary combines durations until it reaches 256 distinct loads. This fixed cap bounds collision costs. Beyond it, the solver sorts partial totals with the remaining spans and combines equal neighbours. This can cost extra when many levels recur. Worst-case time is O(n log(n+1)) with linear storage, including output. No table survives a call.
