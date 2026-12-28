# Sharing prefix results across readers and edits

A small immutable input can serve many readers asking for different amounts
of the same computation. Save the output and the state after each row.
Keep a few complete immutable replies too. After a new input arrives, check
only as far as the next reader needs, even if a longer reply is still cached.

## Contract

Create one `Share(begin, step)` for a fixed pair of pure, deterministic,
total functions. Call `get((config, rows), k)` sequentially with
`0 <= k <= len(rows)`. Starting at `begin(config)`, each
`step(state, row)` returns the next state and one output. Return the tuple
of the first k outputs in order. State, input and output must be deeply
immutable. Readers may retain results and must accept sharing by value.
No output may depend on k, future rows, clock, side effects or unrecorded
reader settings. For example, normalizing by the last requested row would
break this contract.

Use a fixed schema of plain integers, strings and tuples. Equal fields must
be interchangeable, including all settings affecting the computation.
Represent changed rules in config or use a new engine. The engine holds
the current snapshot itself for identity checks. New objects require
content checks. No revision number or probabilistic equality is trusted.

Examples in `experiment.py` include a receipt with running totals, a
paragraph layout with vertical positions and a queue assigning work to
the earliest free worker. Each application shares its own instance across
readers. Input creation, delivery and the reader's use of all k elements
are common to every method.

## Why a delayed check is safe

The retained row and state pairs form one valid execution under the retained
settings. The first `checked` rows also match the active snapshot. On a
different snapshot with equal settings reset `checked` to zero. Compare
retained rows against the requested prefix **before** looking up an answer.
After the first mismatch at index i, remove every result longer than i,
discard the suffix, and resume at the state after i rows. Different settings
restart the entire scan. Empty requests leave the cache alone.

By induction, equal rows from equal initial states give equal outputs and
states. An unchecked suffix cannot be returned or extended until validated.
For example, after computing ten rows, a two-row request on a changed
version can leave the ten-row tuple in memory. A subsequent ten-row request
on that same version must check rows three through ten before a hit is legal.
Even after several short versions, comparisons use the actual retained rows.

## Alternatives and cost

- `direct` starts over on each job. `exact` remembers complete replies by
  size. `grow` also extends one output list using its final state. Both
  caches compare whole versions on identity changes, stopping on a length,
  settings or row mismatch, and clear on any difference.
- `repair` uses the delayed checks above. All caches keep four answer sizes
  in insertion order and bypass inputs over 64 rows without disturbing the
  current entry. This limits retention, and can miss profitable large jobs.
  Known one-off work can use `direct` immediately.
- The first request pays setup, k steps and packing k references. Once
  validated, a size hit on the same object takes constant bookkeeping.
  A new size costs k packed references even if every output already exists.
  Each extension step appends one output. Repair also saves one row/state
  pair. A switch can require up to k row comparisons for repair, with
  content-dependent equality costs. Trimming d rows releases d outputs and
  d checkpoints, scans at most four sizes and drops invalid replies.
  Releasing the last reference to old inputs or nested objects can also cost
  their full size.
- Between calls repair retains one source, setup and tail, at most 64 output
  references, 64 row/state pairs and four tuples holding at most 256 output
  references in total. A fifth reply can exist during insertion. Payloads,
  old rows pinned by checkpoints and caller-held answers cost extra. Large
  cumulative states can make the checkpoint payload quadratic. The examples
  use small fixed-size states for each configuration.

## Full-stream checks

Run `python3 -B experiment.py` and `python3 -B check.py` with Python 3.10+.
Each stream starts cold. The table shows **step calls / packed tuple slots**
per application. Each column returns the full sequence of tuples. Counts
match across all three applications, while the work inside a step differs.

| Stream | Jobs | Direct | Exact | Grow | Repair |
| --- | ---: | ---: | ---: | ---: | ---: |
| Stable fan-out | 24 | 312 / 312 | 52 / 52 | 24 / 52 | 24 / 52 |
| Edit row 21 | 288 | 3744 / 3744 | 624 / 624 | 288 / 624 | 68 / 316 |
| Deferred longer query | 13 | 92 / 92 | 92 / 92 | 88 / 92 | 28 / 52 |
| Sizes 1 through 24, four times | 96 | 1200 / 1200 | 1200 / 1200 | 24 / 1200 | 24 / 1200 |
| Equal fresh inputs | 12 | 288 / 288 | 24 / 24 | 24 / 24 | 24 / 24 |
| Edit first row | 12 | 288 / 288 | 288 / 288 | 288 / 288 | 288 / 288 |
| Alternate settings | 12 | 288 / 288 | 288 / 288 | 288 / 288 | 288 / 288 |
| Oversized bypass | 4 | 52 / 52 | 52 / 52 | 52 / 52 | 52 / 52 |

Each stable group repeats sizes 4, 8, 16 and 24 six times. Editing row 21
between 12 such groups costs repair 24 initial steps plus 11 extensions of
four steps each. Both grow and repair make 288 identity checks, 11 settings
checks, 231 row comparisons and 288 answer probes. Repair has 273 hits,
saves 68 checkpoints, discards 44, inspects 44 cached sizes and evicts 11
tuples holding 264 slots. Grow has 240 hits and evicts 44 tuples. The
deferred stream asks for four rows on eleven changed versions before one
last full request. Repair compares 61 rows against grow's 231.

The demo also prints setup calls, cache probes, hits and bypasses. Entries
inserted equal probes minus hits. The `trims` column counts inspected
sizes, `retired` counts evicted tuple slots and `discarded` counts removed
output-list entries. These are logical operations, independent of allocator
behavior and whether a caller still holds a tuple.

For the row-21 stream, repair is worthwhile over grow if the work saved on
11 starts, 220 steps and 308 packed slots exceeds its net additional
bookkeeping and retention costs. Stable inputs favor the simpler grow policy
on those counts. Fresh equal inputs still require 264 row comparisons.
Alternating settings saves no application work and adds metadata costs.
Cycling through too many sizes defeats tuple sharing. No timings are inferred.

This combines familiar memoization, prefix scans, checkpointed replay and
demand-driven incremental computation. The design choice under test is
retaining an unchecked suffix alongside several immutable replies while
validating only the requested portion. No novelty claim is made.
