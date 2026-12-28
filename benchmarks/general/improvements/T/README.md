# Index only the rows exposed by an edit

Consider a production schedule that passes every check except possibly
machine 3. While a planner adjusts only that machine's downtime, all such
schedules form a fixed set. If together they use only slots 0 and 4, a
change from slots {0, 7} to {0, 9} cannot change the answer. Schedules
outside the set may use slot 9, but they already fail another check.

The same reasoning applies to any conjunction of pure independent tests
on fixed rows with one replacement at a time. The output must depend only
on whether all tests pass. In particular, the identity of the first
failure must be unobservable. One application beyond these examples is
a product catalogue with editable numeric ranges. Once every other filter
has been applied, minima and maxima of the remaining products can certify
that a new price range accepts all of them.

## Maintaining the set online

The original rejection buckets defer partitioning during a run of edits.
The competing rotating filter order preserves a stronger fact about each
bucket. A row stopped at stage K has passed every preceding stage.
This implementation combines both techniques with a doubly linked order,
an index built on demand for the current candidates and reuse of immutable
output frames.

When K changes, remove it and send its rejects through just the suffix
after K. Every other rejected row still fails at the same first remaining
stage. Everyone previously accepted still passes the remaining stages.
Consequently the old winners followed by the rows surviving the suffix
are exactly the input to K at its new position at the end. Moving K in
the linked order takes constant work even if the suffix is long.

In this candidate order, the newly exposed rows are exactly those with
a zero in the previous frame. Keep that list of zeros. Each edit to K
produces a new list in candidate order. Equal lists imply identical
frames, including when switching stages. On a change, set the former
zeros to one, clear the new zeros and freeze the byte array. All other
rows remain hidden. Only when another stage changes do we commit K's
final failures to its bucket and remove them from the candidates. This
restores the first-failure invariant. An equal replacement needs no work
beyond comparing the rule and appending the previous answer.

## Specializing the last test

The first replacement uses ordinary row tests. On a second effective edit
to the same stage with at least two candidates, build one local index.

* **Machine masks.** Let U be the bitwise OR of candidate reservations on
  this machine. Each reservation intersects a mask V exactly as it
  intersects V AND U. Equal projections preserve all failures. A zero
  projection accepts everyone.
* **Literal exclusions.** Concatenate candidate byte strings and record
  exclusive ends. One failed search proves absence everywhere. For a hit,
  binary search finds its starting line. Count the hit only if it ends
  within that line. Even when it crosses a boundary, a later start in the
  same line cannot fit, so resume at the next line boundary. This also
  preserves overlapping hits in the next line. Empty phrases match every
  line. After C divided by the bit length of C searches, rounded down,
  scan the remaining lines separately. This caps binary search work at
  O(C) for C candidates. Byte search and copying still cost real work.
* **Delivery disks.** If the farthest corner of the candidate bounding
  box fits, so do all candidates. Squared distance is the sum of two
  terms independently maximized at coordinate endpoints. Compare with
  the squared radius inclusively using integer arithmetic.

For dense delivery requests the competing implementation already checks
the global box and uses column masks if at least half the initial disks
cover it. Here that same gate selects a different representation. Split
the integer box at its two midpoints on the first uncertain disk. Test
individual points only in nonempty quarters whose corners fail coverage.
Keep each disk's exceptions and each row's rejection count. Add the new
exceptions before removing the old ones. A row in both never crosses zero,
so a zero crossing is exactly a visible change. More than one stored
exception per row on average triggers a single conversion to the rotating
algorithm. The conversion reclassifies the current rows and discards one
duplicate initial frame.

## Work and limits

With R rows and M rules the rotating path starts with at most R M tests.
Releasing B rows from zero-based position J costs at most B (M − J − 1)
other tests. Leaving a run may require a scan of its candidates. Building
a summary costs O(C) row visits plus the size of the data processed.
The worst edit can still test every candidate. Workspace is O(R + M)
entries plus packed bytes and the sizes of integer values. For E edits
and D visible changes, the result needs E + 1 references and about
R (1 + D) bytes of frame data, with at most one extra frame on conversion.

For example, the hidden-change test has 128 conditions and 64 rows stopped
by the first one. Each of the other 127 conditions changes once. After
classification the linked order needs no suffix tests, no scans for
stage positions and no new byte frames. The rotating list rival changes
positions by searching and shifting stages and returns 128 separate frames.

The table gives counts reconstructed by `check.py` on the two visible
seeds. The denominator counts only final-stage row tests in the rotating
rival after equal replacements are skipped. The numerator counts tests
resolved by whole-set decisions. For text it counts only complete misses
on packed strings. Each such search still examines the packed data.

| Job and seed | Summaries | Rows gathered | Whole-set decisions | Row tests covered |
| --- | ---: | ---: | ---: | ---: |
| Machines 1 | 8 | 23 | 21 | 53 / 156 |
| Machines 2 | 12 | 61 | 21 | 105 / 366 |
| Exclusions 1 | 16 | 58 | 32 | 108 / 232 |
| Exclusions 2 | 16 | 82 | 22 | 105 / 315 |
| Delivery 1 | 11 | 80 | 24 | 176 / 324 |
| Delivery 2 | 12 | 165 | 25 | 342 / 660 |

Both dense jobs required 60 global box tests per algorithm. After assigning
144 points to quarters, seed 1 used 24 quarter tests and 370 point tests
against the rival's 864 point tests. Seed 2 used 48 and 494 against 1728.
The count updates also required 141 and 120 increments or decrements,
respectively. These units exclude classification on the rotating path,
list operations, frame construction and release. They establish no
elapsed-time result.

Short runs can end just after paying for a summary. Frequent text matches
can make packing, searching and then scanning individual lines more costly
than testing each line once. Long repeated lines also inflate temporary
storage. Loose boxes can add corner checks without saving point tests.
With recurring rule values across unrelated runs the original cached
column intersection can avoid repeated predicate work that this method
does again.

Run `check.py` with the original `trial.py` and the independent
`competitor.py` as its two arguments. It compares the complete tuple of
byte frames with direct scanning, cached columns, rejection buckets and
the rotating rival on both seeds and additional edge and stress cases.
