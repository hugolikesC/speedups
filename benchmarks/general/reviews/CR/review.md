# A transfer test for byte projections

**Verdict — a niche optimization.** Regular layouts remain a good fit for
strided row selection. Indexed triangle meshes break the constant-stride
assumption. On those meshes, compiling a view join removes all intermediate
payload copies. Sharing repeated views then reduces descriptor construction
at the cost of extra indexing. Neither change reduces the final output size.

## New workload and competing plan

For an immutable tuple of valid half-open integer ranges over a `bytes`
source, return the exact concatenated bytes in order, including duplicates.
Each frame supplies new contents with the same bounds. The application
expands a 12 × 12 grid of quads into a triangle stream. The 169 vertex
records are shuffled and each quad's diagonal varies. Each corner requests
three adjacent two-byte position fields from a 12-byte record.

The competitor fuses adjacent nonempty ranges in request order and compiles
all remaining slices into one `operator.itemgetter`. Applying it to a root
memoryview produces views for a single join. This avoids a Python slice loop
per frame. It also handles irregular offsets and overlaps.

The improvement uses dictionary encoding of **whole fused ranges**. At
32 or more runs, assign each distinct pair its insertion index. Decline
sharing if the first 32 contain over 16 distinct keys or the distinct count
ever exceeds half the total runs. Otherwise compile one getter for unique
slices and another for the original order of their indices. Equal ranges
always view identical bytes within a frame. Expanding the indices therefore
preserves every requested repetition without caching any frame data.
`extend` keeps the previous successful bulk plans and applies this fallback
only to direct misses with at least 32 input ranges.

## Accounting

Seeds 29 and 83 gave the following counts **per seed** on four mesh frames.
All methods produced 20,736 identical output bytes. Each compilation scans
its own bounds once. The integrated version first pays the old rejection
cost of seven inspections.

| Mesh work | Previous | Compiled competitor | Integrated fallback |
|---|---:|---:|---:|
| Setup pair inspections | 7 | 2,592 | 2,599 |
| Fused pairs built during setup | 0 | 864 | 864 |
| Dictionary calls / entries | 0 / 0 | 0 / 0 | 864 / 169 |
| Retained slice / expansion arguments | 0 / 0 | 864 / 0 | 169 / 864 |
| Apply-time original pair visits | 10,368 | 0 | 0 |
| Temporary byte pieces / bytes | 10,368 / 20,736 | 0 / 0 | 0 / 0 |
| Views including roots | 0 | 3,460 | 680 |
| Getter calls | 0 | 4 | 8 |
| Temporary list or tuple slots | 10,368 | 3,456 | 4,132 |
| Join inputs | 10,368 | 3,456 | 3,456 |

The previous fallback retains the original 2,592 pairs. Both new plans
temporarily store 864 run references and construct one getter per retained
argument group. Each dictionary call also appends one index to a temporary
list. The list and dictionary are released after setup. No per-frame cache
maintenance occurs. For K input ranges, R runs and L output bytes, preparation
takes expected O(K) work and O(R) extra space. Execution takes O(R + L)
work and O(R) space beyond the output. Counts cover Python objects and
payload materializations, excluding allocator traffic and internal C buffers.

Relative to the competitor, sharing saves 695 views per frame but adds 169
tuple slots and a getter call per frame. Reuse pays only if the net per-frame
saving covers the extra setup over the plan lifetime. Counting views alone
cannot establish elapsed break-even.

## Attempts to falsify

* **Ordered vertices.** Four frames need just 16 views in the old row plan.
  Both standalone joins require 3,460. The integrated plan keeps the row path.
* **Unique shuffle.** A single frame costs both joins 865 views. The sharing
  test wastes 32 dictionary calls and insertions.
* **Misleading prefix.** Eight vertices repeated four times precede 832
  distinct vertices. Sharing incurs 457 calls and 433 insertions before
  abandoning the attempt, saving no views over the competitor.
* **Missed opportunity.** Repeating a block of 32 different vertices 27
  times defeats the prefix test. It declines after 32 calls even though only
  32 views plus a root would suffice per frame.

Run `python3 -B independent.py` for the standalone comparison. Append
the directory containing the original `experiment.py` to also check the
old and integrated plans. A byte-by-byte oracle checks output order and
saved replies. The small checks enumerate all 1,000 ordered triples of
intervals on three bytes, repeat each triple 32 times as a second case,
and include an empty request. No timing measurements were taken.
