# Auditing cached intervals with packing manifests

At each station a positive quantity adds units to an open carton. A zero
seals a partially filled carton, if present. The state is the current fill.
Each closed carton carries the absolute station index and the number of
units packed. The contribution is the complete ordered manifest, with
consecutive identical entries represented by one entry and a copy count.
Joining two manifests combines matching runs at the boundary. This preserves
order under regrouping and makes a repeated station compact even at
2⁶³ − 1 visits.

The independent oracle fills cartons one unit at a time for ordinary
intervals. For a repeated station it uses integer division on total units
or a single seal operation. Each engine receives immutable, unhashable
wrappers that reject comparisons and truth tests. The audit checks exact
types, values, empty identities and mutator returns. It checks saved replies
again after dropping the engines.

## Cases

- Two ordinary streams mix packing previews, repeated station forecasts,
  changes in quantities, early seals and cache clears.
- The adversarial stream first edits the same positions across consecutive
  batches. It varies the fill entering unchanged gaps, edits a previously
  stable gap and moves the edit region across block boundaries. A partial
  final block, duplicate writes and bulk updates exercise invalidation.
  It repeats at capacities 1, 16 and 17 to cover single-state, dense and
  sparse storage. Large repetitions at several stations precede a change
  from filling to sealing and back at the same index.
- An empty array exercises identity and no-op calls.

Run `python3 -B audit.py PATH_TO_INTERVAL PATH_TO_CANDIDATE` after reviewing
the two modules. The tested streams contain 400 queries, 258 repetitions,
172 replacement batches and 11 clears per engine. Both engines matched
the oracle on these streams. A mismatch stops the script with its scenario
and operation.

These finite checks cover valid sequential operations only. They do not
prove correctness for all state spaces or bound memory use. Reuse of a
cached gap depends on its incoming state. Varying that state can require
another scan of a long unchanged gap, and moving edits can discard the
partition entirely.
