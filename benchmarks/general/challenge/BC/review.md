# Eager repair for editable prefix reports

The submitted sparse repair scheme transfers to deterministic scans where
edits are separated by points of state convergence. Its main risk is an
uninterrupted chain. Correcting the first relative packet can change every
reading, leaving no work for the pending-position mask to skip.

The challenger processes only the current patch. It keeps the final write
per index, sorts by position and repairs the entire affected region before
answering. Stock balances come from prior outputs. Document lines retain
their rendered suffix and number. Both scans stop on matching outgoing
state **after** replacing the current output, since excess or text can change
without altering that state.

For sensors, a change of d in the final reading shifts all four values of
each following relative packet by d. A byte array marks absolute resets
and temporarily marks later edits in the same patch. A native search finds
the end of each shift. The next replacement uses its repaired predecessor,
so even inserting or removing a reset works. Immutable tuples preserve
earlier replies. This translation rule needs additive deltas.

Sorting b edits costs O(b log b). After O(n) initialization the challenger
repairs each affected row at most once per patch, copies n references into
a full snapshot and retains one short prefix for reuse. Shifts allocate
temporary slices. This favors frequent full reports. A one-row report
following a first-packet correction can still trigger a whole-stream
rewrite, where a demand-driven implementation can stop at one row.
No elapsed-time result is claimed.

Run `python3 -B check.py PATH_TO_TRIAL_PY` for both seeds and small
differential cases including repeated writes and changed reset positions.
