# Keeping alternatives in reserve during batch repairs

A changed winner does not always require reexamining every alternative. Keep a proposed answer and enough evidence to rule out its competitors. Update the evidence when an input changes, and revisit alternatives only where the proof fails. A bound may be loose. It must stay on the safe side after every write.

For example, a task starts at time 20 because one predecessor requires it. All other constraints give at most 17. If no earlier start increased by more than 2, the alternatives now give at most 19. Checking the chosen constraint alone is enough if it now gives 19 or more. If it gives 18, inspect the incoming edges at this task.

This extends **Reusing the last answer with one local repair** and the independent **Local repair can handle more than one exception**. The latter uses two-sided record highs, recomputation from the first uncertain task and a forward search cursor. This implementation keeps those starting points and adds evidence about the unselected alternatives. The evidence is specific to each problem. Monotone hull scans, maximum bounds, ordered dictionaries and priority queues are established methods.

## Contract

Call `improved(payload)` with an operation, configuration, immutable initial rows and ordered batches. Each write replaces one existing row by index. Only the state after the entire batch is observable. The result is a tuple containing the initial answer and one immutable answer per batch. Equal answers can share storage. All maintained state is local to the call. Counts below include preparation and distinguish the cost of constructing changed answers.

### Heights and the upper hull

For `profile`, the configuration is `None` and the rows are integer heights at consecutive horizontal coordinates. Return strict upper hull vertices in order. Drop interior collinear points.

Begin with the strict record highs from each end up to a highest point. Any sample omitted has points at least as high on both sides. It cannot be a strict upper vertex. A monotone stack removes any remaining nonvertices. Repeatedly finding the first maximum of a shrinking prefix retrieves its records backwards. If more than three quarters would remain, switch to a linear forward pass over the remainder. This bounds the total prefix lengths by a geometric sum even on rising terrain.

Keep the last write at each slot. Compare edited interiors to their old chords using integer products. Where neither endpoint fell, the new endpoint chord still covers every old hidden sample except a write above the old chord. Where either endpoint fell, construct the upper hull of that gap's **interior alone** on demand. A point hidden by other interior points stays hidden under any endpoint changes. Discard a cached interior hull on a write inside that gap. If the outer vertices might change horizontal positions, discard all such caches after the repair.

On the interior hull, height minus the new chord is concave. Its successive slopes decrease, so binary search finds a maximum. If positive, walk the contiguous positive part. Only these vertices can escape the chord. Combining them with edited outer vertices and raises in unopened gaps includes every possible strict vertex. One ordered hull pass finishes the repair. This remains valid when adjacent endpoints fall together or an initially harmless write becomes visible.

Initial work and working space are linear in the number of samples. With h outer vertices, locating each distinct edited position costs O(log(h + 1)). A cold gap of m samples costs O(m) to prepare. With q cached vertices and a newly exposed candidates, a warm query costs O(log(q + 1) + a). A repair revisits the outer hull and sorts the combined candidates if extras appear. Releasing cached chains can be charged to their construction. Frequent interior edits and a changing hull can force repeated construction and sorting. The independent per-sample bounds can also be cheaper for many harmless writes.

### Earliest starts in a dependency graph

For `schedule`, the configuration is the task count. Rows are destination, source and nonnegative delay, sorted by fixed destination. Sources precede destinations. The answer includes every start time, with zero as the lower bound.

One initial pass keeps the winning row and the runner-up arrival at every nonempty destination. During a batch use the old start times to evaluate writes. A new arrival above the old maximum may take over as candidate, adding the former owner's current arrival to the alternative bound. Other nonowner writes can only increase the stored bound. Mark every destination where the owner changes value or a challenger exceeds the old maximum. Repeated writes may leave extra marks or loose bounds.

Before the first mark, the old maximum still has a witness and no incoming edge exceeds it. Induction in task order makes this prefix exact. During the suffix pass, let R be the largest positive change among already processed times, or zero. Each alternative's source has increased by at most R, so its arrival is at most the stored bound plus R. Test the current candidate against this new bound. On success retain the adjusted bound. On failure scan the contiguous destination group in both directions from the candidate and recover the exact best and runner-up. A tie is sufficient because only times are returned. Stop after the last mark if no time changed.

For V tasks and E edges, preparation costs O(V + E) work and space. Each batch pays for the writes, the visited suffix tasks and the alternative edges in failed groups. Copying a changed answer costs O(V). The independent suffix scan visits every edge from its first uncertainty. Here a large rise in a disconnected component can force all groups to fail. Loose bounds also accumulate across batches. A short stream with few changes may never recover the extra setup cost.

### First matching document lines

For `search`, the configuration is a byte term and a nonnegative limit. Return the first matching line indices paired with their first byte offsets. Zero limit and empty term have constant answers for a fixed line count.

Keep visible hits in line order and scan the immutable initial lines only as far as necessary. Store replacements beyond the visible cutoff without searching them. In the already inspected but hidden region, all lines are known misses except evicted hits and pending replacements. A min-heap lists precisely these exceptions. A dictionary holds their cached offsets or latest bytes, plus writes in the never-inspected suffix.

After editing the old prefix, reorder only if a new hit entered. Move any overflow to the heap. Fill vacancies by taking exceptions in increasing order, then resume the cursor if necessary. Every skipped line before the cursor is a known miss. Every deferred replacement overrides the older value at that index. This gives the exact ordered prefix even when several visible hits disappear together.

For p lines reached and w writes, at most p + w byte searches are needed. A pending value overwritten before exposure costs no search. Search lengths still matter. The independent cursor starts by copying all n line references. Here the cursor reads the initial tuple directly. Space beyond replies is proportional to the peak numbers of visible hits, pending entries and batch writes. Heap operations cost O(log(n + 1)) each. Reordering s candidate hits can cost O(s log(s + 1)), plus copying the visible answer. Bulk insertions and evictions can make this expensive. Offset-only edits of visible hits can require exactly as many searches as the independent cursor.

## Checked examples and limits

These are operation counts derived from the small examples in `check.py`. They measure different kinds of work and give no elapsed speed comparison.

* **Peak.** A 129-sample profile has two fixed ends and one peak lowered 16 times. The independent gap scan checks 126 interior samples per lowering, or 2016 after initialization. Both methods start with the full profile. The new method prepares the two 63-sample interiors once, retaining two vertices apiece. Each lowering needs two slope comparisons, two maximum separation tests and a three-point outer hull pass. Changing both interiors at each step defeats this reuse.
* **Chain.** A complete ordered graph of 33 tasks has 528 edges. Sixteen successive increases to the first delay translate every later time equally. Both methods evaluate 528 initial arrivals. Counting one edit evaluation per batch, the suffix method evaluates 528 + 16 × 529 = 8992 arrivals. The bound passes at all 32 destinations each time, giving 528 + 16 × 33 = 1056 arrivals here. This includes rechecking the edited owner. Both return 17 vectors of 33 times. The new method also maintains the owner and bound arrays. In the disconnected example, all 31 later groups fail on every rise and the method visits every edge.
* **Withdrawn hits.** Both cursors initially inspect 201 of 257 lines. An insertion hides a later hit, 16 replacements affect one hidden line and a deletion restores the old prefix. The independent cursor makes 201 + 18 = 219 searches. Deferral gives 201 + 2 + 1 = 204 plus dictionary and heap maintenance.

With B batches, the fixed-interior peak family takes O(n + B) work here and O(n) per lowering in the independent scan. On the uniformly translating chain, work including vector copies is O(E + BV) here and O(E + B(E + V)) in the suffix scan. The examples depend on the stated structure. All three applications still admit batches that require linear work or more.

The schedule bound also works in a dispatcher choosing the highest-scoring available machine per job type. Keep a selected machine and an upper bound on all other scores. If load updates give a certified cap on each score increase, test the updated winner against the adjusted bound. For a specified tie order, require strict superiority or include that order in the comparison. A change without a safe cap requires a fresh selection.

Run `python3 -B check.py` with the original and independent Python modules as its two arguments, in that order. The checker imports trusted source, compares all five implementations on both supplied seeds, and exercises additional deterministic traces, dense edits, repeated indices, ties, large integers, empty inputs and saved replies. It checks agreement with full recomputation. It does not establish a performance ordering.
