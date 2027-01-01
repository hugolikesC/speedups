# What still paid for planning?

This is a descriptive split made after seeing the [wider results](WIDER.md). Each row starts with the 192 calls at nominal size eight. Keep only calls for which 0.43 would try a plan and the trial would not return early. Read the main solution from its source, then count the range calls in that function.

Single count means exactly one range call with a single name as its argument. Two ranges counts all functions with two calls. Other collects the remainder. The last column divides the 0.43 time of the single-count group by the full 0.43 time of all 192 calls. This includes the work of the functions themselves. It does not predict the time a better decision could save.

| Python | Pass | Still analysed | Single count | Two ranges | Other | Single count share |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 3.13.18 | 1 | 44 | 31 | 4 | 9 | 65.91% |
| 3.13.18 | 2 | 45 | 32 | 4 | 9 | 65.36% |
| 3.15.3 | 1 | 45 | 31 | 4 | 10 | 65.35% |
| 3.15.3 | 2 | 46 | 32 | 4 | 10 | 64.98% |
