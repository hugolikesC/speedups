# Reusing movement costs across terrain profiles

**Verdict — niche result.** On a synthetic 512-cell map, the original
adaptive method saved 256 of 17,408 translation bytes versus direct replay.
An eager competitor that groups equal compiled maps needed 10,496. Restricting
comparison to reachable tile classes lowered that to 3,072, including
compilation and signature creation. It also required an extra translation
call and a one-time scan of 256 class IDs. These are work counts. They do
not establish a runtime improvement.

## Transfer and competing methods

Each input byte describes a game tile. A fixed path of p tables maps the
raw tile to a terrain class. Each of k movement profiles gives a traversal
cost for every possible class. Return k immutable byte buffers in profile
order. Preserve the input cell order in each buffer and keep old answers
valid. Only value equality matters. Each table is exactly 256 bytes and
both input tuples have 1–64 entries. Calls are sequential.

* **Direct** executes the path once per buffer and shares its result.
* **Online** reproduces the original two decisions. Fold the path when
  cumulative volume exceeds 256 bytes, then push it into every output
  above 256k bytes. Include the crossing call in both decisions.
* **Eager** composes all tables up front. **Intern** additionally groups
  equal composed tables, translates just one representative per group
  and uses a prebuilt `itemgetter` to recover the requested order.
* **Project** modifies Online. On first crossing 256 bytes, enumerate
  the distinct values of the combined path f once. For k > 1 and at most
  128 reachable classes, use this domain R to group the output tables
  before pushing the path into them. The threshold for the last pass
  becomes 256u, with u surviving representatives. For one output, skip
  discovery. Above 128 classes, skip the grouping step to avoid producing
  keys longer than half a table. That cutoff is a heuristic.

The reusable rule applies to any finite intermediate domain. Two outputs
g and h agree for every input after f exactly when g and h agree on the
image of f. Every reachable class has a preimage, which proves the converse.
Here `R.translate(g)` is the exact ordered signature. Dictionary equality
checks the full signature, including any collision. The first member
represents its group. A gather is necessary only for repeated positions.
This is common subexpression elimination using restricted lookup tables.

## Falsification

Run `python3 -B independent.py`. Seeds 107 and 211 change tile encodings,
movement costs, profile order and cells. Both yield the counts below by
construction. The terrain examples have p=2, k=32 and eight reachable
classes. All 32 source tables differ, but only four distinct behaviors
remain. The rare scenario has p=1 and 128 reachable classes. Its profiles
agree on every cell of the first buffer and all differ on the final cell.
Grouping by observed cells alone would return a wrong last reply.

Each entry gives receiver bytes / calls to `bytes.translate`, including
all compilation and projection. Counts are per seed for the full ordered
outputs. Inputs are lengths in bytes.

| Inputs | Direct | Online | Eager | Intern | Project |
|---|---|---|---|---|---|
| 512 | 17408 / 34 | 17152 / 34 | 24832 / 65 | 10496 / 37 | 3072 / 38 |
| 512 + 2048 | 87040 / 68 | 84736 / 67 | 90368 / 97 | 18688 / 41 | 12288 / 46 |
| 256 + 768 | 34816 / 68 | 34304 / 68 | 41216 / 97 | 12544 / 41 | 13056 / 72 |
| 64 | 2176 / 34 | 2176 / 34 | 10496 / 65 | 8704 / 37 | 2176 / 34 |
| Rare 8192 + 1 | 270369 / 66 | 278560 / 97 | 270368 / 96 | 270368 / 96 | 282656 / 129 |

**Costs outside the translation counts** are printed separately. For each
grouping, both methods attempt k dictionary insertions, assemble k indices
and retain u representatives. Intern submits 8,192 key bytes per case.
Project submits 256 on the first three cases, zero on the cold case and
4,096 on rare. Its discovery also processes 256 integer keys once and
packs 8 or 128 distinct codes. Key lengths describe submitted data. Hash
caching, equality comparisons and allocation costs are unmeasured.
Both methods gather 32 references per grouped nonempty reply. Intern
gathers 32, 64, 64, 32 and 0 respectively. Project gathers 32, 64, 32,
0 and 0. Online and Project make 1, 2, 2, 1 and 2 volume decisions
respectively. Each folds and pushes at most once. Discovery dictionaries
are temporary. The plan stores at most p+k tables, one fixed index order
and bounded counters, with no per-request history.

For a first input n > 256 with grouping enabled, Project and Intern both
pay 256(p−1) to fold. Project then pays kr + un + min(n, 256u) receiver
bytes, where r is the number of reachable codes. Intern pays 256k + un.
The advantage disappears when kr + min(n, 256u) reaches 256k. This
comparison omits the separate costs above. Subsequent chunks can change
the outcome. At 256 + 768 the first chunk pays for all 32 profiles, and
Intern wins. On rare, projection buys nothing and both adaptive methods
pay for a late compilation. For a long stream with the same groups,
Intern and Project eventually do the same payload work. Reuse helps most
when profiles frequently change between maps and many rules coincide on
the reachable terrain. Known group labels would avoid discovery entirely.

Independent indexing verified all five methods, output order and retained
answers after engine release. Fifty extra checks vary reachability across
the guard, include duplicate and singleton outputs, and test both gradual
and immediate compilation. Separate calls interleave two plans.
