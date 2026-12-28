# Keeping failed candidates valid across edits

A single changed input can invalidate one failed test while leaving thousands of other failures intact. An existence query can use those failures again even if several successful answers intervened. The method here keeps a separate proof for each tested candidate and uses an inverted index to find which proofs an edit can invalidate.

For example, imagine three plans A, B and C. A fails and B succeeds. C is still untested. A change that could repair A puts it back in the queue. There is no need to test it while B still works. If B later breaks, search the queue with the current durations. If A had remained provably infeasible, that search could skip A entirely.

## Interface and invariant

`improved(payload)` receives the predicate kind, initial cell values, fixed rows and a complete sequence of single-cell replacements. It returns one plain Boolean per replacement in order, including unchanged writes. The first answer follows the first write. All state belongs to that call.

Each candidate is in exactly one of three states.

* A failed candidate has a certificate that still proves failure.
* At most one successful candidate has a certificate proving success.
* An untested or invalidated candidate awaits evaluation.

A deterministic evaluation records the cells it reads. If none changes, induction on the reads gives the same values, branches and next addresses. This includes addresses computed by an automaton. A changed dependency retires its certificate and returns that candidate to the queue. Additional edits can accumulate while the queue waits. Rechecking always uses current values. A surviving winner proves existence immediately. With no winner, an empty queue means every candidate has a valid failure certificate. Neither the winner's identity nor the order of successful rows is requested.

The general implementation uses a set of readers per cell and a set of dependencies per tested row. Retirement erases the row from all its reader sets. This is ordinary dependency tracking applied to a lazy existential search. The original watched-input method uses one sufficient set. The competing serial-number method records the union of failed reads in a search or the final winner's reads. Both can discard the work of unrelated failures when that union changes.

The same separation applies to a parts catalog where the question is whether any assembly can be built from current stock. A failed assembly can register just one unavailable component if that alone proves failure. A successful one needs to cover all required parts. Returning the first available assembly in catalog order would require extra work.

## Compact representations

The sparse index handles large row sets. With at most 128 rows, short integer masks can encode the recipients of an edit. These are engineering choices for the corresponding predicates.

* **Words.** Each attempted word gets a new bit. Each transition records the bits that read it. Intersecting with the live bits ignores earlier paths, including a path made unreachable by a changed transition. Only live hits return to the queue. The bit budget is the larger of 32 and twice the row count. If the remaining bits cannot cover the queue, the evaluator drops all certificates and starts fresh. A table larger than 32 times the total word length goes to the sparse index to avoid repeated large clears.
* **Schedules.** A plan keeps its bit across retries. Waiting until release and adding a duration are monotone operations. Shortening a duration preserves a winner, and lengthening it preserves an already missed deadline. As in serial-number invalidation, only the opposite direction can require work. A decrease consumes that job's failure registrations. A later scan installs them again only for reached jobs. An older prefix can cause an extra retry but cannot hide a required one.
* **Coverage.** Each undirected edge stores the XOR of its rings' bits over all traversals. Reversal gives the same ray test and pairs cancel. Changing an endpoint toggles precisely that mask if the edge's crossing changes. The result is true when any ring bit is set. This refines the competing incident-edge index by merging shared edges. It also uses the complementary ray observation. A closed walk switches between positive and nonpositive heights an even number of times, so the parity on x > 0 equals that on x ≤ 0. The equality case matters at the origin. The index chooses the initially smaller x side, adds all vertices that could enter it anywhere in the supplied batch and omits edges with neither endpoint in that set. A segment between two points outside that side stays outside. This conservative pass needs the full batch, without any assumption about edit order.

For a two-state automaton on a small alphabet, the competing bit-parallel assignment method already avoids repeated word scans. This version additionally compiles the effect of setting each transition to zero or one. With `a` active symbols there are `M = 2^(2a)` relevant assignments. The column for bit weight b alternates b zeros and b ones. Dividing `2^M − 1` by `2^b + 1` gives the complementary pattern, so a single XOR constructs the column. Each word runs over all assignments at once. Each edit then selects a precomputed assignment and its Boolean reply. The extra tables take O(aM) entries and are used only for at most three active symbols and at least M edits.

## Work and limits

With N cells, R rows and E edits, the sparse index uses expected O(N + R + E + T) work for constant-cost predicate steps. T counts candidate starts and reads actually performed. Every removal can be charged to an earlier registration. Space includes the copied cells, queue, E replies and all live row-cell memberships. Mask processing adds bit operations and the word implementation pays for each table reset. Coverage scans the cells, edits and ring edges during setup. Update work then depends on the number of distinct retained edges incident to the edited vertex. Coordinate arithmetic costs depend on integer size.

Three checked examples illustrate the tradeoffs. The counts below follow from the loops and input construction.

* In `local-losses`, 64 disjoint one-job plans always miss deadline zero. There are 320 writes, of which 192 shorten a duration. Serial-number invalidation checks all 64 plans on every decrease, giving 12,288 job visits. The queue checks 64 on the first write and one on each remaining decrease, giving 255 visits.
* In `shared-edges`, 64 rings traverse the same square in either direction. Each of 64 moves touches two retained edges per ring. The incidence control makes 192 initial crossing calls and 256 per move. Merging edges needs three initial calls and four per move. Building and releasing the masks still costs work.
* In `shared-root`, every edit invalidates every word. Both the serial-number and mask searches execute 5,120 transitions. The mask version also retires tickets and clears its table 39 times. It can lose here. Unshared edges and short streams can also favor simpler methods.

Run `python3 -B check.py trial.py competitor.py` with the trusted modules. Both visible seeds, small synthetic streams, boundary geometry, repeated jobs, redirected paths, dense and sparse registrations, empty jobs and retained answers are checked against direct evaluation. These checks establish agreement on the tested inputs. The work counts give no elapsed-time comparison.
