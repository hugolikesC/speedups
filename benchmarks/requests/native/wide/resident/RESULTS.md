# How much of the table reached physical memory?

In six fresh workers per method and case we measured the change in resident set size (RSS) between the prepared worker and its first complete query batch. Each cell below is the median of **within-worker changes**, in KiB. All cases here have 16,384 inputs. Each root reaches four questions. See the [plan](PLAN.md), [collection details](README.md) and [driver](driver.py).

| Possible questions | Reached | 3.13 Masked | 3.13 D | 3.15 Masked | 3.15 D |
|---:|---:|---:|---:|---:|---:|
| 65,536 | 128 | 2,064 | 0 | 2,072 | 0 |
| 65,536 | 8,192 | 10,256 | 560 | 10,280 | 24 |
| 65,536 | 65,536 | 10,384 | 11,032 | 10,272 | 9,208 |
| 1,048,576 | 128 | 2,064 | 0 | 2,080 | 0 |

D reduced additional resident memory in the sparse and partially occupied examples. When every question was reached, the direction differed between interpreters. On this Mac, one page is 16 KiB. An allocation can reuse space already resident in the process. A zero change does not imply zero cost.

The million-question example illustrates why the [allocation measurements](../memory/RESULTS.md) need a separate interpretation. The dense table alone is 160 MiB. Its first response added about 2 MiB of resident pages. Many reserved pages need never be touched. A process can also keep pages after an engine is released.

Both full reports include a smaller dense case, the range, an update, clearing the cache, destruction, collection and process peaks. Across both versions these tables cover 120 separate workers on one arm64 Mac.

* [CPython 3.13.18](PY313.md) and [raw observations](py313.json)
* [CPython 3.15.3](PY315.md) and [raw observations](py315.json)

From this directory, reproduce either report with `python3 -I -B -S driver.py --report py313.json` or change the filename to `py315.json`. These commands need only Python 3.10 or later.
