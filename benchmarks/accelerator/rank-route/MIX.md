# How much does the mix of requests matter?

These checks were designed **after** the [main comparison](RESULTS.md). They reuse its job medians and change no timed observation. Each input contains 4,096 rows. Each comparison chooses the fastest fixed control again across all six alternatives.

The first two subsets divide the 99 natural requests by which engine Automatic chose. In the omission checks, remove one or two applications in every possible way. Report the lowest remaining ratio of best fixed time divided by automatic time. These checks ask whether one or two unusually expensive jobs account for the original advantage. They do not establish performance on another population.

## CPython 3.13.18

| Natural requests | Count | Automatic ms | Best fixed | Fixed ms | Ratio |
| --- | ---: | ---: | --- | ---: | ---: |
| All | 99 | 15.28148 | Columns | 21.04558 | 1.3772× |
| Routed to Columns | 80 | 8.23804 | Columns | 8.16133 | 0.9907× |
| Routed to Getters | 19 | 7.04344 | Getters | 6.98348 | 0.9915× |
| Without BM | 98 | 14.86385 | Columns | 19.61017 | 1.3193× |
| Without BA and BM | 97 | 14.56904 | Columns | 18.52010 | 1.2712× |

### A hypothetical mix of two fixed sizes

Here each application is equally likely. Within each application a fraction of calls asks for all rows and the rest asks for exactly 16. This uses the separate First 16 and Full panels, whose input records differ. The model linearly combines the measured sums of job medians. It cannot predict a latency percentile or account for interactions between calls.

| Fraction requesting all rows | Best fixed | Best fixed ÷ Automatic |
| ---: | --- | ---: |
| 0% | Columns | 0.9863× |
| 1% | Columns | 0.9931× |
| 5% | Columns | 1.0172× |
| 10% | Columns | 1.0416× |
| 25% | Columns | 1.0911× |
| 50% | Columns | 1.1357× |
| 75% | Getters | 1.0775× |
| 90% | Getters | 1.0226× |
| 95% | Getters | 1.0071× |
| 99% | Getters | 0.9954× |
| 100% | Getters | 0.9926× |

* Automatic reaches at least 1.00× against every fixed method when the full share is between approximately 2.06% and 97.40%.
* Automatic reaches at least 1.10× against every fixed method when the full share is between approximately 28.78% and 69.84%.

## CPython 3.15.3

| Natural requests | Count | Automatic ms | Best fixed | Fixed ms | Ratio |
| --- | ---: | ---: | --- | ---: | ---: |
| All | 99 | 14.94706 | Columns | 20.65635 | 1.3820× |
| Routed to Columns | 80 | 7.81725 | Columns | 7.70431 | 0.9856× |
| Routed to Getters | 19 | 7.12981 | Getters | 7.09019 | 0.9944× |
| Without BM | 98 | 14.56968 | Columns | 19.27350 | 1.3228× |
| Without BM and BZ | 97 | 14.15704 | Columns | 18.04456 | 1.2746× |

### A hypothetical mix of two fixed sizes

Here each application is equally likely. Within each application a fraction of calls asks for all rows and the rest asks for exactly 16. This uses the separate First 16 and Full panels, whose input records differ. The model linearly combines the measured sums of job medians. It cannot predict a latency percentile or account for interactions between calls.

| Fraction requesting all rows | Best fixed | Best fixed ÷ Automatic |
| ---: | --- | ---: |
| 0% | Columns | 0.9861× |
| 1% | Columns | 0.9936× |
| 5% | Columns | 1.0197× |
| 10% | Columns | 1.0455× |
| 25% | Columns | 1.0961× |
| 50% | Columns | 1.1396× |
| 75% | Getters | 1.0955× |
| 90% | Getters | 1.0299× |
| 95% | Getters | 1.0114× |
| 99% | Getters | 0.9977× |
| 100% | Getters | 0.9944× |

* Automatic reaches at least 1.00× against every fixed method when the full share is between approximately 1.90% and 98.31%.
* Automatic reaches at least 1.10× against every fixed method when the full share is between approximately 26.62% and 74.10%.

## Arithmetic

Let p denote the full share from zero to one. For each method with totals S for short requests and F for full requests, the modeled cost is (1 − p) S + p F. To reach a ratio r against every control, subtract r times the modeled Automatic cost from each control cost and require all six differences to be nonnegative. Intersect the six linear constraints with the unit interval. The [calculation](mix.py) uses exact rational arithmetic on the original half-nanosecond medians until display.
