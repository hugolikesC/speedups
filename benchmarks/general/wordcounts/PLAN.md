# Complete-document word ranking protocol

## One known application

Use all 58 versions of `tools/verify.py` in the [published history](../histories/PLAN.md)
in their existing order. This is a follow-up on an observed example. There is
no selection or holdout test here. Compare the original `vocabulary/complete`
task and two additional approaches on the same full bytes and answers.

The original loader pins the history file, extracts one path, reconstructs
each complete byte string and checks every revision digest. Do this before
measurement. No method receives an edit, an offset, an identifier, a
digest or a vocabulary from a later revision. No historical text runs as
code. Exclude loading, imports, precompiled constant tables and verification
for every method.

A token is a maximal run of ASCII letters, digits or underscore. Ignore
a run starting with a digit. Non-ASCII bytes separate runs. Count exact
case-sensitive occurrences including comments and string literals.
Assign IDs 0 through 175 to the distinct tokens of the first snapshot,
sorted by bytes. A new name has no ID, and a vanished name has count
zero. Return a plain tuple of eight plain integer IDs after each snapshot,
ordered by decreasing count and then increasing ID.

## Five methods

1. **Direct** uses the original byte regular expression, Counter and a
   stable full sort of IDs by score.
2. **Builtin** uses the same counts and `heapq.nlargest`.
3. **Package** uses the same counts, discovers changed scores by
   comparing consecutive vectors and supplies replacements to checked
   `speedups.ranking.TopK`.
4. **Split** classifies all bytes with `bytes.translate`, splits the
   result on spaces and applies Counter and stable full sorting.
5. **Incremental** uses the same byte classes and checked TopK. It
   discovers matching text and recounts differing whole-token regions
   in the two snapshots. A full refresh replaces this path when the
   estimated counting cost is too high.

The first three run the original unmodified `histories.run`. Direct,
Builtin and Split may reuse an answer on unchanged scores. Split and
Incremental can skip identical adjacent documents, of which the fixture
has none. Each method constructs the vocabulary and first answer inside
the clock, using one count of the initial document. Split and Incremental
also allow digit-leading runs in temporary counters. No such run can
match a valid name. Incremental includes checks on every initial name,
the count bound and the type of each document.

## Evidence

Freeze the plan, source modules, test, reporter, original loader, original
manifest and both original comparison records, the ranking and revision
modules and the input fixture before timing. Require the prior manifest
digest, matching loader and algorithm hashes, and matching original
input and answer digests on both releases. Use the original independent
split-and-tally reference with explicit ordered pairs. Reject any output
mismatch including a wrong container, item type or tie order.

An untimed replay of the region rule records full counts, patched and
identical documents, old and new interval bytes and inserted separator
bytes. Check these byte totals against the actual inputs to counting
in a separate test. These diagnostics exclude all searching, comparing,
bookkeeping and ranking. Elapsed time includes those costs.

## Timing and summaries

Use ordinary GIL CPython 3.13 and 3.15, `PYTHONHASHSEED=280173`, one
interpreter at a time. Start every pass with fresh state. Warm up each
method once in the order above. Score ten passes per method using the
five cyclic relabelings of (0, 1, 4, 2, 3) and their reversals, ordered by
the SHA-256 digest of the compact JSON list of method names. Each method
occupies every position twice. Every ordered pair occurs twice as adjacent
methods within a row.

Collect generation zero before each pass. Start `perf_counter_ns` before
stream construction. Sample after receiving and retaining the first
answer. Stop after exhausting the stream and releasing its state while
retaining every reply. Compare complete replies outside the clock and
discard them before the next pass. Each method's `ns` records contain
one warmup then ten measured [complete, first] nanosecond pairs. Reject
a nonpositive duration or a first duration exceeding the total.

The complete stream is primary. Report the setup-through-first measure
separately and include minima, maxima, sums and medians. Compute twice
each median as the sum of the fifth and sixth sorted durations. Divide
each control median by the Incremental median, including the lowest
control median chosen in hindsight. Values above one favor Incremental.
Identify losses and ties before rounding. Report each interpreter
separately without fitting parameters, pooling versions or applying
a speed threshold.

The separate transfer interface starts with a supplied fixed vocabulary.
It uses the same tokenization and ID rules but charges a different
initialization task. Keep those measurements separate.
