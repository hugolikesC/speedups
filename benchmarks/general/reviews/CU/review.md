# Consecutive-job reuse under changing order

**Verdict — a useful niche optimization.** The original eight-output
guards saved work with a stable task tuple. Merely permuting the same
requests defeated every cross-job hit. Matching by task value recovered
most of that work without routing knowledge. A specialist that shared
unfinished searches still did substantially less work.

## Transfer test

Run `python3 -B independent.py` with Python 3.10+. Seeds 37 and 89 each
generate ten jobs per family on eight synthetic warehouse floors. Each
request asks for the shortest walk between two open cells. A lookup first
resolves an optional floor redirect, then reads the immutable floor plan.
Walls and redirects can change, including edits hidden by a redirect.
Results are integer distances in request order, with −1 for unreachable.

* **Fixed** repeats the same tuple of 48 routes plus 16 duplicates.
  **Shuffle** permutes that multiset every job with identical floor edits.
* **Moving** changes the destination for every origin each job on static
  floors. No exact request repeats across consecutive jobs.
* **Near** replaces every floor every job. Each route takes one step and
  no two routes in the job share a resolved origin.

All five paths use the same breadth-first search, including its setup.
**Direct** starts a search per request. **Within** caches exact tasks
and source values only for the present job. **Original** is the unchanged
LastMap implementation. **Keyed** is the proposed general change.
**Origin** is an application-specific challenger. It retains one queue and
distance array per resolved floor and starting cell from the preceding
job. Each search pauses after a complete vertex expansion and resumes for
new goals. FIFO discovery gives final distances, so advancing the queue
cannot invalidate a returned integer. A different floor object forces a
fresh search. No method sees future jobs.

## Results including first use

Each entry is **searches started / vertices expanded**, summed over both
seeds. A start fills 144 distance slots. An expansion checks four adjacent
cells. The script also counts queue insertions, including the initial cell.

| Family | Replies | Direct | Within | Original | Keyed | Origin |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Fixed | 1,280 | 1,280 / 90,131 | 960 / 68,049 | 238 / 16,900 | 180 / 12,872 | 87 / 6,735 |
| Shuffle | 1,280 | 1,280 / 90,131 | 960 / 68,049 | 1,280 / 90,131 | 180 / 12,872 | 87 / 6,735 |
| Moving | 480 | 480 / 34,148 | 480 / 34,148 | 480 / 34,148 | 480 / 34,148 | 48 / 4,098 |
| Near | 1,280 | 1,280 / 1,280 | 1,280 / 1,280 | 1,280 / 1,280 | 1,280 / 1,280 | 1,280 / 1,280 |

For Shuffle the two first jobs together cost 128, 96, 128, 96 and 48
starts respectively, in table order. The 48 starts in Origin on Moving
all occur on first use. Each method's full 4,320 distance answers were
checked after subsequent jobs and engine disposal. Additional checks cover
a disconnected cell, a shorter path after a wall edit, empty and reversed
requests, duplicate tasks, callable changes and fresh equal values.

## Repair and costs

`ByTask` keeps a previous-job dictionary of immutable answers and dynamic
read traces. It matches each distinct argument once and emits the answer
at every occurrence. It checks prior reads in order against a job-local
lookup cache, stopping at the first different identity. An unchanged
read prefix forces an unchanged next lookup or return. A miss records a
new trace. This needs pure builders, stable hashable task and lookup keys,
immutable values and answers, and a fixed snapshot during each job.
Equal tasks must be interchangeable regardless of position. Here the
keys are integer triples. Changing the builder object drops all prior
records. In-place mutation of retained values or untracked configuration
would invalidate this proof.

The maintenance counts below are for Shuffle. Source gets include
validation. Matches are task or origin dictionary lookups. Installs are
task or origin records placed in the current dictionary.

| Method | Source gets | Matches | Installs | Value identity checks | Trace writes |
| --- | ---: | ---: | ---: | ---: | ---: |
| Direct | 2,560 | 0 | 0 | 0 | 0 |
| Within | 312 | 1,280 | 960 | 0 | 0 |
| Original | 1,674 | 0 | 0 | 0 | 2,560 |
| Keyed | 312 | 2,240 | 960 | 1,680 | 360 |
| Origin | 320 | 1,754 | 474 | 405 | 0 |

Original additionally installs 160 page references and 1,674 guard
entries on Shuffle. On Fixed it validates 1,328 entries, visits 603 for
pruning, carries 488 and returns four whole tuples unchanged. It tests
two identities per job. Keyed tests one callable per job. Within and
Keyed install 312 local source values apiece on Shuffle. Origin performs
2,560 zone dictionary probes and installs 160 zone resolutions. All
methods fill one output slot per request except Original on Fixed, which
fills 1,024. Counters exclude synthetic input creation and testing.

Against Within on Shuffle, Keyed saves 780 search setups (112,320
distance slots), 55,177 expansions and 59,862 queue insertions. Those
savings must pay for 960 extra task probes, 120 extra local value probes,
1,680 identity checks, 360 trace writes and retaining up to 48 records
between jobs. Origin retains up to 5,448 distance and queue slots between
these jobs. During replacement the old and new tables can coexist.

Moving shows the limit of exact output caching. Only the specialist
finds work shared across different goals. On Near, Keyed pays 2,304
validation checks and 2,560 trace writes without saving a search over
Within. Original switches to direct execution on 18 jobs. A cheap
admission rule for Keyed would switch to Within for one job after two
consecutive jobs with no previous-record hits, accepting a cold restart.
That rule is a suggestion and is excluded from the counts.

This combines established memoization, dynamic dependency tracking and
resumable breadth-first search. The experiment measures work, with no
claim of novelty or elapsed-time improvement.
