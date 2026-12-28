# An editable cutting list as an interval audit

A workshop cuts parts in order from strips of fixed length. The state is
the amount already used on the open strip. When a part would overflow
it, record the unused material and open a fresh strip. An exact fit
leaves a full strip open until another part arrives.

Each reply includes the final state, number of parts, total material in
parts, number of strip changes, waste, first and last change locations
with their offcuts, and the sum of the part ordinals that caused changes.
Locations use absolute list indices. Ordinals start at one for each
request. Joining consecutive reports shifts the right ordinals by the
left part count, so the order of the operands matters.

## Independent checks

For ranges, the oracle tracks free space and lists the offcuts. For a
repeated part, integer division gives the number that fit initially and
on each new strip. The change ordinals form an arithmetic progression.
This also covers counts up to 2⁶³−1 without expanding them. Every visit
uses the same absolute index.

The script checks both implementations against the oracle, including
exact types and the return values of edits and clears. It rechecks prior
replies after dropping the engines. Opaque parts and reports reject
comparison, hashing, truth tests and indexing by the evaluator.

* Ordinary revisions mix partial and full cutting lists, changes to part
  sizes, repeated-part estimates and cache clears.
* The adverse sequence edits two paths, reads only part of the array,
  edits a sibling and returns to the full range with different incoming
  states. It crosses the pending-block reset threshold and tests duplicate
  writes. A full-strip marker and a one-unit integer compare equal in
  Python but have different meanings. Runs cross the jump-to-cycle
  threshold and enter previously visited paths.

Run `python3 -B audit.py /path/to/interval.py /path/to/candidate.py`
with the reviewed modules. The ordinary case has 87 operations and the
adverse case has 537 per engine. All 578 returned pairs per engine
matched immediate and retained-answer checks.

The last two passes each visit the same 65 positions in order. A
64-position cache that evicts the oldest insertion loses every position
before its next use. Correct output can therefore coexist with repeated
cycle discovery. This bounded audit covers the specified cutting rules
and operation sequences. It cannot establish correctness for every
state machine or contribution type.
