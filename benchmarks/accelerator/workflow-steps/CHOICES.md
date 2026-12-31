# Two ways to reuse paths

The [study plan](https://github.com/hugolikesC/speedups/blob/3f477ff465f6eb0999dc369b27ef922928677129/benchmarks/accelerator/workflow-steps/README.md) sets the comparison before the second group of applications is opened. [BY](python/BY/README.md) took 18,959,420 ns in total across the 96 development job medians. [BO](python/BO/README.md) took 19,184,751 ns. Roughly 1.2% separates them on one machine. This small difference determines the primary solver and its rival for the next test.

Both use very little storage for a single walk and share information across long walks within the same call. BY records jumps along branches where paths merge. BO answers requests ending on earlier branches by visiting the branches in order and looking up the needed ancestor. The [reference](model.py) doubles distances over all states, independent of how many of them any particular query visits.

## Development ranking

The [records](measurements/screen.jsonl) contain 6,912 timed calls on CPython 3.13. Each cell sums medians in nanoseconds across 24 applications. Each job was repeated three times with a newly shuffled method order. [Recompute the ranking](screen.py) to check the choice.

| Method | Tiny | Single | Medium | Batch | Total |
| --- | ---: | ---: | ---: | ---: | ---: |
| BY | 11,164 | 313,836 | 5,105,499 | 13,528,921 | 18,959,420 |
| BO | 23,123 | 312,751 | 5,090,543 | 13,758,334 | 19,184,751 |
| CR | 22,252 | 398,500 | 5,136,290 | 13,779,126 | 19,336,168 |
| CI | 22,877 | 314,125 | 5,097,042 | 14,034,000 | 19,468,044 |
| CO | 21,538 | 310,917 | 5,287,419 | 14,170,748 | 19,790,622 |
| BT | 15,081 | 323,630 | 5,352,123 | 14,167,167 | 19,858,001 |
| BH | 24,793 | 316,836 | 5,532,625 | 14,170,751 | 20,045,005 |
| AE | 58,709 | 406,210 | 5,295,331 | 14,302,628 | 20,062,878 |
| G | 23,459 | 311,043 | 5,205,751 | 14,686,625 | 20,226,878 |
| BQ | 19,417 | 326,749 | 5,188,834 | 14,800,915 | 20,335,915 |
| BD | 24,544 | 314,334 | 5,643,708 | 14,384,415 | 20,367,001 |
| BW | 22,960 | 342,126 | 5,790,625 | 14,600,418 | 20,756,129 |
| BP | 16,705 | 377,584 | 5,279,044 | 15,191,415 | 20,864,748 |
| CJ | 20,706 | 323,293 | 5,589,668 | 15,454,082 | 21,387,749 |
| BU | 19,960 | 325,879 | 6,777,083 | 18,030,122 | 25,153,044 |
| BJ | 19,041 | 326,667 | 7,508,958 | 19,238,543 | 27,093,209 |
| AN | 24,168 | 311,630 | 8,057,796 | 20,711,333 | 29,104,927 |
| AA | 19,455 | 331,918 | 8,516,420 | 21,515,959 | 30,383,752 |
| AM | 21,293 | 365,998 | 9,033,332 | 21,555,707 | 30,976,330 |
| D | 20,378 | 403,624 | 9,572,916 | 22,208,543 | 32,205,461 |
| AS | 18,662 | 301,917 | 9,578,084 | 23,086,586 | 32,985,249 |
| AY | 30,084 | 370,044 | 10,080,792 | 24,599,791 | 35,080,711 |
| R | 15,878 | 381,963 | 11,837,751 | 24,704,043 | 36,939,635 |
| V | 18,711 | 373,250 | 11,773,166 | 28,762,251 | 40,927,378 |
