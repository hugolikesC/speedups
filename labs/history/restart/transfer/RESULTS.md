# Keeping file results across Python launches in three more projects

Each row covers 16 consecutive first-parent commits. Fresh and resume launch Python 16 times. Resume saves a new generation after every commit, including the first. Together sees the entire history up front and launches once. Each method returns every result in sorted path order. See the [preselected inputs](PLAN.md) and [reproduction guide](README.md).

Times are medians of six totals in milliseconds on CPython 3.13.18, Git 2.56.0 and one arm64 Mac. Ratios divide the medians. The last column counts rounds where resume beat fresh. The warmup is excluded.

## Outlines

| Project | Fresh | Resume | Together | Fresh / resume | Resume / together | Fresh / together | Wins |
|---|---:|---:|---:|---:|---:|---:|---:|
| Requests | 2,134.387 | 1,648.823 | 191.490 | 1.294× | 8.610× | 11.146× | 6/6 |
| Flask | 2,393.321 | 1,579.841 | 216.225 | 1.515× | 7.306× | 11.069× | 6/6 |
| pytest | 5,350.838 | 1,993.987 | 506.324 | 2.683× | 3.938× | 10.568× | 6/6 |

## Counts

| Project | Fresh | Resume | Together | Fresh / resume | Resume / together | Fresh / together | Wins |
|---|---:|---:|---:|---:|---:|---:|---:|
| Requests | 1,555.187 | 1,526.905 | 128.158 | 1.019× | 11.914× | 12.135× | 5/6 |
| Flask | 1,567.534 | 1,464.457 | 126.620 | 1.070× | 11.566× | 12.380× | 6/6 |
| pytest | 1,664.609 | 1,533.205 | 142.427 | 1.086× | 10.765× | 11.687× | 6/6 |

## Inputs for one run of either job

Paths count appearances over all 16 revisions. All three methods share duplicates within a revision. Checks count file evaluations. Bytes count uncompressed source received from Git. Unchanged counts transitions with an identical mapping of selected paths to blobs.

| Project | Paths | Fresh checks | Resume checks | Together checks | Fresh bytes | Resume bytes | Unchanged / 15 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Requests | 576 | 576 | 51 | 51 | 5,954,036 | 729,836 | 3 |
| Flask | 1312 | 1280 | 114 | 114 | 8,954,525 | 1,183,029 | 9 |
| pytest | 4096 | 3888 | 293 | 293 | 48,584,719 | 5,016,512 | 6 |

## Startup and storage

First-call times are medians in milliseconds over six rounds. The file columns give the largest completed generation and the total bytes written over 16 replacements. Peak memory and physical disk traffic can differ. Output is the complete byte count for any one method.

| Project | Job | First fresh | First resume | Maximum file | Bytes written | Output bytes |
|---|---:|---:|---:|---:|---:|---:|
| Requests | Outlines | 125.035 | 145.598 | 10,417 | 166,364 | 167,276 |
| Requests | Counts | 98.214 | 100.433 | 2,148 | 34,359 | 35,271 |
| Flask | Outlines | 143.856 | 154.816 | 29,217 | 466,623 | 491,023 |
| Flask | Counts | 94.673 | 103.869 | 4,555 | 72,866 | 97,138 |
| pytest | Outlines | 325.725 | 342.057 | 105,799 | 1,692,662 | 1,879,110 |
| pytest | Counts | 109.141 | 107.174 | 13,570 | 217,120 | 400,688 |

## How much extra delay would erase the gain?

This sensitivity calculation adds a fixed delay to each of the 15 handoffs between workers, with no extra delay after the final answer. The median threshold is (median fresh − median resume) / 15. The first-tie threshold uses the smallest paired difference. It marks the point where resume ceases to win every round. A positive threshold is the extra time per handoff that brings the comparison to a tie. A negative value means a loss before any delay is added. No network transport was measured.

| Project | Job | Median threshold ms | First-tie threshold ms | Bytes for 15 round trips |
|---|---:|---:|---:|---:|
| Requests | Outlines | 32.371 | 28.387 | 311,894 |
| Requests | Counts | 1.885 | -4.223 | 64,424 |
| Flask | Outlines | 54.232 | 48.868 | 874,812 |
| Flask | Counts | 6.872 | 2.306 | 136,622 |
| pytest | Outlines | 223.790 | 218.005 | 3,173,730 |
| pytest | Counts | 8.760 | 0.499 | 407,100 |

Let B be the total in the last column for one upload and one download of each intermediate file. At v bytes per second, compare `1000 × B / (15 × v)` milliseconds plus any fixed overhead per handoff with these thresholds. This assumes that worker times otherwise remain unchanged and transfers cannot overlap computation.

## Commits with and without file changes

An extra breakdown separates the cold fill, later requests with at least one changed file and requests with no changes. Within each round we add the times of the calls in a group, then take the median across rounds. These totals need not add to the headline medians. A single together call has no per-revision clocks.

| Project | Later commits | Calls | Fresh outlines | Resume outlines | Ratio | Fresh counts | Resume counts | Ratio |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Requests | changed | 12 | 1,615.649 | 1,233.496 | 1.310× | 1,172.598 | 1,186.798 | 0.988× |
| Requests | unchanged | 3 | 395.754 | 268.154 | 1.476× | 296.464 | 240.981 | 1.230× |
| Flask | changed | 6 | 902.782 | 632.801 | 1.427× | 581.403 | 581.561 | 1.000× |
| Flask | unchanged | 9 | 1,350.951 | 788.032 | 1.714× | 893.937 | 765.112 | 1.168× |
| pytest | changed | 9 | 3,008.696 | 1,094.465 | 2.749× | 936.138 | 896.818 | 1.044× |
| pytest | unchanged | 6 | 2,008.964 | 558.169 | 3.599× | 620.453 | 520.218 | 1.193× |

## Requests measured rounds

[Raw data](recordings/requests.json) · [Inventory](requests/inventory.json) · [Revisions](requests/revisions.txt) · [Source digests](requests/sources.json)

Git launches for fresh, resume and together were 32, 29 and 3 respectively. A worker with no missing content skips blob transfer.

| Job | Round | Order | Fresh ms | Resume ms | Together ms |
|---|---:|---:|---:|---:|---:|
| Outlines | 1 | fresh → together → resume | 2,115.630 | 1,689.831 | 193.503 |
| Outlines | 2 | fresh → resume → together | 2,102.307 | 1,673.505 | 189.477 |
| Outlines | 3 | resume → fresh → together | 2,150.027 | 1,638.606 | 194.248 |
| Outlines | 4 | together → fresh → resume | 2,118.747 | 1,589.620 | 196.776 |
| Outlines | 5 | together → resume → fresh | 2,172.014 | 1,645.283 | 182.440 |
| Outlines | 6 | resume → together → fresh | 2,154.104 | 1,652.363 | 174.460 |
| Counts | 1 | fresh → resume → together | 1,544.915 | 1,608.259 | 147.448 |
| Counts | 2 | resume → together → fresh | 1,549.795 | 1,490.713 | 119.653 |
| Counts | 3 | together → fresh → resume | 1,627.016 | 1,516.402 | 123.624 |
| Counts | 4 | together → resume → fresh | 1,659.314 | 1,490.994 | 127.704 |
| Counts | 5 | resume → fresh → together | 1,548.597 | 1,544.425 | 128.612 |
| Counts | 6 | fresh → together → resume | 1,560.578 | 1,537.408 | 155.803 |

## Flask measured rounds

[Raw data](recordings/flask.json) · [Inventory](flask/inventory.json) · [Revisions](flask/revisions.txt) · [Source digests](flask/sources.json)

Git launches for fresh, resume and together were 32, 23 and 3 respectively. A worker with no missing content skips blob transfer.

| Job | Round | Order | Fresh ms | Resume ms | Together ms |
|---|---:|---:|---:|---:|---:|
| Outlines | 1 | fresh → together → resume | 2,413.121 | 1,573.201 | 212.439 |
| Outlines | 2 | fresh → resume → together | 2,337.504 | 1,482.890 | 234.494 |
| Outlines | 3 | resume → fresh → together | 2,391.538 | 1,658.511 | 220.011 |
| Outlines | 4 | together → fresh → resume | 2,360.261 | 1,574.150 | 232.702 |
| Outlines | 5 | together → resume → fresh | 2,395.104 | 1,590.736 | 210.495 |
| Outlines | 6 | resume → together → fresh | 2,414.704 | 1,585.532 | 203.352 |
| Counts | 1 | fresh → resume → together | 1,523.121 | 1,488.527 | 126.379 |
| Counts | 2 | resume → together → fresh | 1,572.175 | 1,471.660 | 117.253 |
| Counts | 3 | together → fresh → resume | 1,576.477 | 1,397.472 | 130.812 |
| Counts | 4 | together → resume → fresh | 1,624.344 | 1,457.254 | 126.862 |
| Counts | 5 | resume → fresh → together | 1,562.893 | 1,497.033 | 135.669 |
| Counts | 6 | fresh → together → resume | 1,541.750 | 1,432.153 | 121.579 |

## pytest measured rounds

[Raw data](recordings/pytest.json) · [Inventory](pytest/inventory.json) · [Revisions](pytest/revisions.txt) · [Source digests](pytest/sources.json)

Git launches for fresh, resume and together were 32, 26 and 3 respectively. A worker with no missing content skips blob transfer.

| Job | Round | Order | Fresh ms | Resume ms | Together ms |
|---|---:|---:|---:|---:|---:|
| Outlines | 1 | fresh → together → resume | 5,351.096 | 1,954.309 | 509.424 |
| Outlines | 2 | fresh → resume → together | 5,335.160 | 2,065.084 | 503.223 |
| Outlines | 3 | resume → fresh → together | 5,350.580 | 1,976.057 | 568.801 |
| Outlines | 4 | together → fresh → resume | 5,323.036 | 2,011.918 | 490.820 |
| Outlines | 5 | together → resume → fresh | 5,357.354 | 1,965.897 | 557.407 |
| Outlines | 6 | resume → together → fresh | 5,429.901 | 2,013.123 | 493.739 |
| Counts | 1 | fresh → resume → together | 1,683.755 | 1,526.587 | 167.780 |
| Counts | 2 | resume → together → fresh | 1,669.741 | 1,524.327 | 145.881 |
| Counts | 3 | together → fresh → resume | 1,704.597 | 1,591.373 | 138.974 |
| Counts | 4 | together → resume → fresh | 1,659.477 | 1,480.779 | 121.529 |
| Counts | 5 | resume → fresh → together | 1,645.217 | 1,539.823 | 123.620 |
| Counts | 6 | fresh → together → resume | 1,600.039 | 1,592.551 | 148.428 |

The recorded times cover source analysis only. No third-party application or test suite ran during this experiment.
