# How much does protecting a favorite cost?

[Algorithm](../../labs/ranked_search/weighted/GUARDED.md) · [Original experiment](RESULTS.md)

This exploratory comparison uses the same 32 queries after opening the data. The second favorite was chosen because it minimized the earlier total. Each cap limits the work relative to the favorite on any fixed input. The two factors compare work with the best of all eight supplied orders on each input. They apply even to matches absent from this workload.

The deterministic column bounds actual work. The lottery bounds expected work. Individual draws can exceed either limit. Totals charge whole files in bytes. They include all six misses. The solver uses no hit data. Passes counts scans to find the optimal expected factor. Displayed factors are rounded, with all comparisons performed on exact rationals.

## Favorite order `natural`

| Cap | Deterministic factor | Expected factor | Deterministic bytes | Expected bytes | Passes |
|---:|---:|---:|---:|---:|---:|
| 1.00 | 10852.447115 | 10852.447115 | 23,443,775 | 23,443,775.0 | 15 |
| 1.01 | 100.501553 | 89.509055 | 23,499,934 | 23,514,989.5 | 14 |
| 1.05 | 27.502854 | 22.588346 | 22,823,287 | 22,707,784.3 | 10 |
| 1.10 | 20.976573 | 15.194329 | 22,639,562 | 22,657,738.4 | 9 |
| 1.25 | 13.703936 | 10.488602 | 22,767,024 | 23,099,954.3 | 9 |
| 1.50 | 9.215857 | 7.683655 | 23,316,057 | 23,865,214.6 | 7 |
| 2.00 | 7.540071 | 6.570181 | 23,914,197 | 24,038,413.4 | 8 |
| 5.00 | 6.380185 | 5.946290 | 24,401,428 | 24,210,443.5 | 6 |
| 8.00 | 6.380185 | 5.893004 | 24,500,089 | 24,306,071.1 | 7 |

## Favorite order `small_first`

| Cap | Deterministic factor | Expected factor | Deterministic bytes | Expected bytes | Passes |
|---:|---:|---:|---:|---:|---:|
| 1.00 | 84.471077 | 84.471077 | 21,325,276 | 21,325,276.0 | 11 |
| 1.01 | 84.471077 | 65.694356 | 21,325,276 | 21,364,700.6 | 8 |
| 1.05 | 58.508039 | 37.028236 | 21,385,203 | 21,559,018.8 | 8 |
| 1.10 | 33.461792 | 25.790137 | 21,631,099 | 21,726,259.5 | 7 |
| 1.25 | 17.762185 | 15.600006 | 21,862,501 | 22,048,544.0 | 8 |
| 1.50 | 13.278949 | 11.230346 | 22,476,153 | 22,883,487.8 | 8 |
| 2.00 | 9.732718 | 8.577851 | 23,665,053 | 23,651,386.4 | 7 |
| 5.00 | 6.590383 | 6.046154 | 24,413,431 | 24,219,639.6 | 7 |
| 8.00 | 6.380185 | 5.893004 | 24,500,089 | 24,306,071.1 | 7 |
