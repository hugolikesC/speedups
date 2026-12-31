# Duration at each net load

An interval adds its weight at its start and subtracts it at its end. Sweep changes in time order, charging each gap to the load before the next change. Equal timestamps create no gap, so their order cannot introduce a spurious level. The opening and closing gaps count idle time.

A difference array handles horizons up to three times the event count. Otherwise a dictionary combines equal timestamps. At 128 keys, saving at least a quarter of endpoint records justifies continued aggregation. Lower reuse triggers a bounded run of raw appends before another attempt. A late change in repetition can go unnoticed during that run.

Timestamp tables hold at most 2,049 keys and duration tables at most 2,048. Dictionary access is expected constant time. Fixed caps bound collision chains. Sorting and merging partial records takes O(n log(n+1)) worst-case time and O(n+1) space for n events.
