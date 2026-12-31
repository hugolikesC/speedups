# Duration at each signed load

Ordered disjoint intervals contribute their lengths directly. Uncovered time goes to zero. An overlap or reversal restarts the calculation. With at most twice as many ticks as intervals, a dense array stores boundary changes.

Otherwise, each endpoint packs its time above 21 low bits. Adding 1,048,576 maps every signed change into 48,576 through 2,048,576. Keys fit in 71 bits. Sorting puts boundaries in time order. Charge the preceding load only when time advances, so tied changes create no spurious durations. A final boundary closes any idle tail.

Dictionary updates take expected constant time. Flushing after 512 distinct loads bounds collision work per update independently of input size. Sorting and merging the partial totals combines repeated levels. This can require a second sort. Worst-case time is O(n log(n + 1)) for nonempty batches, with O(n + 1) space.

Run `python3 -IBS -bb check.py` for direct and analytical checks.
