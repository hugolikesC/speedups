# Group rows by the check that previously rejected them

A row that failed one test has a short proof of rejection. Index rows by
that test. When a source changes, each invalidated group also supplies a
sample of rows that used to fail together. Try the first newly observed
failure early on the next row of that group. This works even when a source
change moves the failure to a different stage for every row.

## Contract

`Gates(rows, sources, rules)` exposes `.result` initially and returns a
complete immutable `bytes` answer from `.change(key, value)` after each
single assignment. Byte i is 1 exactly when every test accepts row i.
Rows and rules are fixed sequences. Each rule is `(dependencies, test)`,
where dependencies is a sequence of distinct source indices and
`test(row, sources)` returns a Boolean. Use nonnegative
indices and include **every** source the test can read, even conditionally.
Extra dependencies are safe. Values are immutable. Only the editor changes
its private source list. Supply assignments as they happen.

Checks must be total, deterministic, independent of execution order and
free of observable side effects. Outcomes may be statistically correlated.
The interface excludes first-error reports, callback traces and pipelines
where one test needs an earlier result. Examples include catalog filters
after facet edits, scene visibility tests after camera or layer edits and
row acceptance under changing import rules.

## Why it is exact

* Every row is in exactly one bucket, either PASS or a check that actually
  returned false. An inverse dependency list maps the edited key to checks.
  A failure outside that list still proves rejection. Detach all affected
  buckets and PASS before processing any of them, so a row moving between
  buckets is visited once. A key with no dependents needs no work.
* A passing row only needs the affected checks. If it now fails, stamp it
  with the current run of edits to this key. Until a different relevant
  key is edited, all outside checks still pass on this row. Switching keys
  replaces the run token in constant work, invalidating old stamps.
  An invalidated failure without that proof must consider **all** checks.
  Other failures may have appeared while the row was skipped.
* For each detached group, try the old failed check first when available.
  On a miss, scan eligible checks in declaration order, skipping the probe
  already made. Predict the most recent failure in this group. A prediction
  from a row without a stamp can be outside a stamped row's needed set.
  That extra probe must pass and is charged. Two consecutive wrong guesses
  on rejected rows disable prediction for the rest of the group. Passing
  rows provide no replacement failure. No prediction persists across groups.
* Reinsert under an observed failure or PASS. Write changed outcomes by
  original row index. Freeze the answer only if a bit changed, preserving
  prior snapshots. These rules maintain the bucket invariant by induction.

## Evidence

Run `python3 -B experiment.py` and `python3 -B check.py` in this directory
on Python 3.10+. All methods are compared byte for byte at initialization
and after every edit. The small check covers all 256 rows combining two
unary and one binary Boolean truth tables on two source bits, all 64
three-assignment paths from zero, empty inputs and a hidden failure.

The table counts **predicate calls including initialization**. Direct
short-circuits in declaration order. Table caches every Boolean and a
failure count per row, refreshing affected columns. Fixed uses the bucket
and stamp logic in declaration order. Sticky always probes the old failure
first. Learn adds the within-group prediction and guard.

| Case | Rows × edits | Direct | Table | Fixed | Sticky | Learn |
|---|---:|---:|---:|---:|---:|---:|
| Local | 768 × 48 | 2,048,592 | 368,640 | 225,936 | 226,224 | 134,784 |
| Broad | 768 × 16 | 710,736 | 1,253,376 | 710,736 | 711,888 | 346,128 |
| Mixed | 768 × 48 | 1,615,232 | 1,044,480 | 498,324 | 460,896 | 405,999 |
| All pass | 128 × 12 | 159,744 | 159,744 | 159,744 | 159,744 | 159,744 |
| Alternate | 128 × 12 | 2,496 | 159,744 | 2,496 | 3,264 | 1,753 |
| Toggle | 128 × 12 | 86,784 | 13,824 | 13,824 | 13,824 | 13,824 |
| Interleave | 128 × 12 | 68,736 | 13,824 | 50,112 | 50,112 | 49,923 |
| Pairs | 192 × 1 | 9,504 | 36,864 | 9,504 | 9,694 | 9,599 |

All cases have 96 checks. Local changes one of 12 categorical controls,
affecting eight checks. Broad changes one shared offset affecting all 96.
Each row admits one setting of its local control and otherwise fails a
rotating check. Mixed adds overlapping rejections and intersperses shared
edits. There are no idle ticks in the counts.

Local and Broad each start at 41,808 calls for Direct and Learn, 73,728
for Table. In Local, Learn visits 7,296 of 36,864 row opportunities and
makes 92,976 calls on edits. It probes 432 bucket slots, detaches 432
groups, appends 7,296 row IDs, stamps 384 rows, changes 768 flags and
copies 36,864 output bytes. Of 2,916 guesses, 1,920 reject. In Broad each
method visits all 12,288 row opportunities. Sticky gets zero hits in
10,752 guesses. Learn gets 7,680 in 10,784 and uses 304,320 calls against
Fixed's 668,928 on edits. That isolates reordering from skipped rows.

## Costs and limits

For R rows, M checks, K keys and E declared dependencies, build K lists
with E entries, M+1 buckets, R stamp slots, R row IDs and two R-byte
answer buffers. Storage is O(K+E+M+R) besides inputs and caller-held
answers. Old tokens retained by stamps number at most R. Table uses RM
additional Boolean bytes and R failure counters.

For d affected checks and v visited rows, an edit makes one source write,
at most one new token, O(d+1) dispatch work, O(v) bookkeeping and the
reported calls. It copies R bytes if output changes. The script reports
initial and edit work separately. Each slot also costs a temporary index
copy. Each detached group needs one pending pair and a replacement list.
Fallback loop visits equal calls minus guesses plus duplicate skips.
Writes count bucket appends or table cells. Table also stores one failure
count per visited row. Flips count flag writes, including positive bytes
on a fresh zeroed buffer. Direct allocates such a buffer per answer.
Copies count bytes frozen. Proven counts matching stamps, even when the
affected set already covers every check.

With uniform call cost C, Local's prediction saves 91,152 C over Fixed
before steering overhead. Against Direct the whole method saves 1,913,808 C
in predicate work. Net benefit requires that saving to exceed additional
setup, dispatch, maintenance and output costs. No elapsed time is inferred.

Pairs gives each prior failure two rows, then all fail check zero. Learn
spends 287 calls on the edit against 192 direct. A costly wrong guess can
dominate even before the guard triggers. Use `policy="fixed"` to decline
reordering. All-pass broad edits save no calls. Toggle repeatedly changes
one key, allowing stamps to survive. Interleave changes a second key while
the first rejects, invalidating that proof. Table then wins by retaining
every check. Cheap tests and sparse groups may favor direct evaluation.

Related techniques include short-circuit evaluation, adaptive predicate
ordering in query engines, incremental view maintenance and watching
constraints for invalidation. The experiment combines these ideas without
a priority or novelty claim.
