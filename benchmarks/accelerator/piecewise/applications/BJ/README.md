# Service charges for a leased compressor

A rental company budgets service costs over a planned number of operating hours. All charges use hundredths of a cent. Each hour incurs a base charge. A credit reduces that charge during the initial break-in period. Its final hour also incurs a single inspection fee. A shorter lease ends without that inspection.

The service reserve uses a synthetic wear schedule. Hour h adds h points, starting at one. After h hours, accumulated points equal h(h + 1)/2. The first hour reaching at least half the planned points pays a higher rate on its own points. Later hours keep that rate. On a twenty-hour lease the change occurs exactly at hour fourteen.

The direct loop charges each hour separately. Rates vary by contract. The model assumes uninterrupted use and leaves monetary rounding to the caller. Extreme durations test integer arithmetic.

Run `python3 -IBS -bb check.py`.
