# Counting load durations in compact time windows

Each event adds its load at the start and subtracts it at the end. Between consecutive changes the load stays constant. The sweep credits that interval to the previous load. Changes at the same time receive no intervening duration.

For n events the solver uses at most 4n + 2 array positions. It can place starts and finishes in two distant windows, restoring their true separation before measuring durations. Sparse windows sort only touched positions. Denser windows scan their slots. Three sample events guide placement. An outlier discards the partial index. The solver then rereads every event and sorts the changes. The wasted work is at most linear.

Dictionary access normally takes constant time. The endpoint dictionary holds at most 513 keys and the duration dictionary flushes at 1,024. Sorting and merging partial totals bounds work even with hash collisions. Worst case time is O(n log(n + 1)) with linear space.
