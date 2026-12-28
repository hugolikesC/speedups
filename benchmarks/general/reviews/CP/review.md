# When a second scan builds too much

**Verdict — a niche optimization.** A prefix index built on second visits
can avoid retaining most of a table after an isolated long scan. Two deep
scans can erase that benefit. A single saved reply rescues a useful family
of repeated polls, but changing just the second rare queue defeats it.

## Transfer to a scheduler

For a frozen ready list, return the first k waiting jobs for a queue in
arrival order, or all with `k=None`. Jobs are never consumed during the
snapshot. Repeated calls can vary k. The result is a tuple of original row
references, including duplicates. Zero returns an empty tuple.

Use `select = Select(rows, "guard", key)`, then `select(value, k)`. Use a
tuple of stable rows, a pure total projection to ordinary integers or
strings, comparable search labels and nonnegative integer limits or
`None`. Calls are sequential. Rebuild after mutations. An equality filter
cannot model changing eligibility or a callback with observable effects.

All methods start with zero projected rows and O(1) setup. No method
receives the query stream ahead of time.

- **Direct** scans to the requested quota on every call.
- **Cursor** keeps the matches and next unread position for each queried
  label. More demand resumes that label's scan. The oldest of 32 entries
  is evicted on overflow. This is strong when few labels are active.
- **First** puts every visited row into its label's ordered list on first
  touch. Queries use the indexed prefix and only extend it when needed.
- **Second** groups a row when it is reached twice. Two lengths track the
  visited and grouped prefixes. Both methods group all labels encountered.
- **Guard** adds one saved answer to Second. A scan that reaches a new
  maximum depth replaces the saved entry if the answer has at most eight
  rows, clearing it otherwise. A scan tying the maximum clears the entry
  because that prefix is now grouped. Shallower scans leave it alone.

The guard tests one label when populated. A saved answer covering the end
of the table contains every match, so any quota can use it. An earlier
stop certifies only quotas up to the saved length. Slice for a smaller
quota, otherwise reuse the immutable tuple. This costs at most one label
and one tuple with eight row references beyond the prefix index. Eight is
a storage policy chosen for this study. Correctness does not depend on it.

## Falsification and costs

Let H and B be the largest and second-largest direct scan depths, padding
with zeros. First reads and groups H rows. Second reads H+B and groups B.
Each row is read once or twice according to the number of direct scans that
would reach it. Second pays B extra reads to save H−B postings. At equal
cost per read and posting this favors Second only if H > 2B, before probes
and allocation costs.

Guard obeys the same two-depth rule on calls that miss the saved entry.
A replay needs no deeper scan than a prior maximum, so H is unchanged and
B can only shrink. The guard adds comparisons and replacements even when
it saves no visits. For known repeated broad searches, use First. For at
most two known calls, direct avoids speculative storage.

## Evidence

Run `python3 -B independent.py` with Python 3.10+. Each list holds 2,048
jobs, including 192 positions biased toward twelve foreground queues and
one job each for two rare queues near the end. The two seeds use different
lists and requests. Foreground limits range from one to four.

In 128 polls, every eighth poll asks for more jobs than a rare queue has.
**One** polls the same rare queue. **Alternate** changes only those labels
to alternate between the two. **Near** requests a single job from one rare
queue, stopping before the end. **Single** keeps just the first rare poll.
The final case consists of two distinct absent queues.

Each cell gives **key calls / postings appended**. One call includes a row
visit and an equality test. All five methods returned identical full tuples.

| Seed and case | Direct | Cursor | First | Second | Guard |
| --- | --- | --- | --- | --- | --- |
| 17 one | 36174 / 0 | 2632 / 47 | 2048 / 2048 | 4096 / 2048 | 2162 / 114 |
| 83 one | 35744 / 0 | 2579 / 48 | 2048 / 2048 | 4096 / 2048 | 2118 / 70 |
| 17 alternate | 36174 / 0 | 4680 / 48 | 2048 / 2048 | 4096 / 2048 | 4096 / 2048 |
| 83 alternate | 35744 / 0 | 4627 / 49 | 2048 / 2048 | 4096 / 2048 | 4096 / 2048 |
| 17 near | 34574 / 0 | 2532 / 47 | 1948 / 1948 | 3896 / 1948 | 2062 / 114 |
| 83 near | 33792 / 0 | 2457 / 48 | 1926 / 1926 | 3852 / 1926 | 1996 / 70 |
| 17 single | 5888 / 0 | 2656 / 48 | 2048 / 2048 | 2162 / 114 | 2162 / 114 |
| 83 single | 5381 / 0 | 2579 / 48 | 2048 / 2048 | 2118 / 70 | 2118 / 70 |
| Both, two misses | 4096 / 0 | 4096 / 0 | 2048 / 2048 | 4096 / 2048 | 4096 / 2048 |

The remaining counters for seed 17, One, show the discovery and output
costs for the same 316 emitted job references.

| Method | Dictionary reads | Inserts | Extensions | Temporary refs | Tuple refs copied | Guard tests / saves / hits |
| --- | --- | --- | --- | --- | --- | --- |
| Direct | 0 | 0 | 0 | 316 | 316 | 0 / 0 / 0 |
| Cursor | 128 | 13 | 22 | 0 | 316 | 0 / 0 / 0 |
| First | 2175 | 98 | 4 | 7 | 316 | 0 / 0 / 0 |
| Second | 2174 | 98 | 7 | 16 | 316 | 0 / 0 / 0 |
| Guard | 225 | 12 | 7 | 19 | 301 | 127 / 4 / 15 |

Reads include prefix probes and bucket lookups. Each insert creates one
group. Extensions count nonempty scans updating a cursor or prefix.
Each prefix scan tests admission once per visited row. Temporary references
count output-list writes. Tuple copies exclude replayed references. There
were no evictions on the reported workloads. The script prints all
counters for every case. Generation, oracle work and instrumentation are
outside these algorithm counts. Hash costs and allocator behavior vary.

On seed 17, Single, the guard performed 127 label tests and four saves with
zero hits. On Alternate it retained all 2,048 postings and used twice the
key calls of First. Two absent queues leave Second and Guard with 2,048
unused postings. Even on One, Cursor retained fewer postings than Guard.
No timing or universal speedup follows from the counts.

Checks cover 6,696 small traces, changing quotas, the storage cutoff, cursor
eviction, exact order, row identity, retained replies after engine release
and the scan bounds after each call. The design combines familiar lazy
indexing, scan cursors and memoization. No novelty claim is made.
