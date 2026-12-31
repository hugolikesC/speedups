# Range statistics from moving endpoints

Scan windows of at most 32 values directly. For longer windows, count visits in both request orders. When both endpoints advance or stay put, adjacent windows save their overlap. A reversal starts a new run. Use the cheaper sweep if it saves more than half the visits.

Within each run, merge starts and ends. Scan each covered interval between successive endpoints once. Subtract the running sum saved at each start from the sum at its end. Two monotone deques retain interval minima and maxima. A newer candidate can replace a weaker one because it expires no earlier. Removing expired intervals exposes the exact extrema.

If both sweep counts exceed six input lengths, build prefix sums and a sparse table over 16-value blocks instead. Two table ranges cover whole blocks. Scanning the first and last 16 values fills any gaps. Overlap preserves extrema. Prefix differences count each value once. The thresholds omit allocation and bookkeeping costs.
