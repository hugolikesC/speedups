# Inventory totals from dated flows

The six fields record dock, shelf and staged cartons, then cumulative receipts, dispatches and carton-nights. Each day replaces the dock with arrivals and staging with picks. Their final values therefore come from the last scheduled day. Zero ticks preserve the starting state.

Let B be the initial dock plus shelf count. Each day changes this combined stock by arrivals minus picks. Subtract the final dock from the resulting stock to recover the shelf. Dispatches increase by initial staging plus all picks less final staging.

On each closing night, count B, that day’s arrivals and all earlier net changes. A change on day i contributes on each later night. For q complete weeks and r extra days, weekday i occurs q times plus once if i is at most r. Its total later nights equal that occurrence count times (r − i), plus seven times q(q + 1)/2.

One scan collects arrivals, net changes and day-weighted changes for the week and prefix. This costs constant space and work independent of elapsed weeks, even with signed imbalances.
