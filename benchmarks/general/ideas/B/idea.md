# One computation for several ordered requests

Three product manuals need different sections, three image previews choose different strides, and three dispatch decisions give different weights to destinations. Independent loops often request the same expensive intermediate many iterations apart. Run the loops in order of their **next requested key**. Compute the smallest pending item once, let every job at that key use it, then drop it. Each job can use the result to decide where to go next.

The method starts on the first request. It needs no observed history, preprocessing of the input, sorted copy, trained policy or memo table. It does require bringing the independent jobs together before returning results.

## Using the scheduler

```python
from experiment import together

def add(i, item, total):
    return i + 1, total + item

rows = (4, 7, 2, 1)
jobs = ((0, 3, 0, add), (1, 4, 0, add))
assert together(rows.__getitem__, jobs) == (13, 10)
```

For this tiny example the shared schedule does four lookups for six visits. Such cheap lookups will rarely justify the extra scheduling. A better use is a costly decode, tile statistic or shortest path search.

* `jobs` is a fixed list or tuple of `(first, stop, initial_state, advance)` records. For each job the reference loop starts at `first`. While `key < stop` it performs `key, state = advance(key, load(key), state)`. All keys and stops are plain integers in `[0, 2**63)`. The caller supplies this contract. No validation pass runs.
* `load(key)` must return an immutable value determined by the key on one fixed snapshot. Advances are independent, deterministic and private to each job. All calls used by the reference loops must succeed, and each loop must terminate. The observable output is the tuple of final states in supplied job order. Per-job visit order is exact. Cross-job callback order, identity of intermediate objects, side effects and exception order cannot be observable requirements.
* `share=False` forces direct execution. By default only two through four jobs are candidates. The scheduler looks for a pair satisfying `first_i < stop_j` and `first_j < stop_i`. These bounds detect potential overlap for nonempty increasing ranges. Empty ranges and gaps can give false positives. Failed tests go directly to ordinary loops. The bound is a policy for short scripts, with no tuning phase.

At any point each live head is exactly the next request of that job's reference loop. Serving it with the same value advances that loop by one step. Every round serves at least one request. This proves termination and exact outputs even if a job moves backwards. When each job is nondecreasing and sharing is active, every head left after a round is strictly larger than the served key, since the inner loop consumes repeats as well. **Exactly one load per distinct requested key** follows. That is optimal in load count when each distinct opaque value must be obtained through the loader. The scheduler never asks for skipped keys.

## Work from cold starts

Run `python3 -B experiment.py` and `python3 -B check.py` with Python 3.10 or later. All data are generated locally. The first program checks complete outputs and per-job key traces for six methods on identical requests. The second exercises short streams, independently counts key comparisons with test wrappers, replays cache replacement and checks object lifetimes. These are counts of work, with no elapsed-time claim.

| Input | Direct loads | LRU 1 | LRU 8 | Turns + LRU 8 | Full memo | Together | Direct → together work | Direct → together key tests |
|---|---:|---:|---:|---:|---:|---:|---|---|
| Manual editions | 99 | 99 | 99 | 65 | 45 | 45 | 7,830 → 3,690 JSON bytes decoded | 102 → 476 |
| Preview policies | 87 | 87 | 87 | 65 | 43 | 43 | 22,272 → 11,008 pixels read | 90 → 440 |
| Dispatch sites | 48 | 48 | 48 | 48 | 27 | 27 | 3,888 → 2,187 edge visits | 51 → 266 |
| Just one origin | 3 | 1 | 1 | 1 | 1 | 1 | 243 → 81 edge visits | 6 → 20 |
| Disjoint ranges | 24 | 24 | 24 | 24 | 24 | 24 | 24 → 24 additions | 27 → 30 |
| Interlaced residues | 36 | 36 | 36 | 36 | 36 | 36 | 36 → 36 additions | 39 → 296 |
| Opposite directions | 32 | 31 | 24 | 24 | 16 | 31 | 32 → 31 additions | 34 → 194 |

Manual section headers determine which child records to skip. Tile contrast selects the next stride. Dispatch computes a vector of distances per origin and each job independently scores that vector. All jobs still do their own consumer work. For example, the three dispatch jobs still score 48 vectors. Even the one-origin control produces three different scores. An ordinary one-entry cache also wins there. The larger examples reuse keys too far apart for the serial eight-entry cache. Giving each job one turn at a time narrows that gap for two examples.

## Cost of discovering and maintaining reuse

Let `m` be the number of jobs, `R` their total visits and `U` the number of shared rounds. Direct execution makes `R` loads and `R + m` key tests. Both paths do `R` advances and return `m` results.

* Startup tests the flag and job count. The pair search costs `G` integer comparisons, at most `m(m - 1)` and never more than 12. A decline adds only that guard and the call into the direct loop. The disjoint control uses three comparisons. A successful search initializes two lists of `m` references and a reusable range.
* A shared run does `U` loads, `U + 1` minimum scans, `mU` job inspections and `R` updates each to heads and states. Counting the initial and subsequent stop checks, minimum and end tests, and successful and failed equalities gives `(R + m) + G + m(U + 1) + (R + mU)` key tests. The table excludes size checks, indexing, allocation, interpreter overhead and comparisons internal to application code.
* The scheduler holds one current payload and no prior items. It releases that reference before the next load. With a payload bound of `B` bytes this costs at most `B` payload bytes plus bounded cursor metadata. Input storage, loader scratch, job states and returned results are application costs. Interleaving can keep several large job states live at once. Consumers retaining payloads would need their own memory budget.
* Each memo control starts empty, performs `R` lookups and inserts on misses. The executable reports probes, evictions before clearing and peak resident entries. Hash table internals are outside the key-test column. Full memo is an unbounded comparison. It holds 45, 43 and 27 entries in the first three cases. Test traces and diagnostic counters are absent from the reusable functions.

Break-even requires saved loader work to exceed the extra scheduling, storage and any cost of exposing cursors. For a uniform load cost `C` and extra cost `H` this is `(R - U) C > H`. For varying loads, sum the costs of the skipped calls. The manual avoids 54 decodes for 374 extra key tests plus bookkeeping. All methods use the same callback interface here. Converting an inline loop to callbacks can itself be expensive.

Interlaced jobs share no keys despite overlapping bounds. Reverse order loses most reuse. Going backwards can even hide reuse from the initial bounds test. The check runs requests `0, 1, 2` and `4, 2` with disjoint initial ranges. Both visits to 2 run. Sequential interactive calls cannot be batched this way. Use direct loops for cheap or disjoint work, and consider explicit loop fusion for identical traversals.

The underlying ideas are established ones. Sorted multiway merge and merge joins bring equal keys together. Loop fusion and common subexpression elimination share computations, while memoization retains previous results. This experiment combines demand-driven cursors and a very small merge to test how much reuse survives with one live intermediate. It makes no novelty claim.
