# Testing edits to interleaved histories

The approach transfers to event logs where each event depends on exactly
one independent slot. A late inventory correction, a paint stroke and a
rescheduled job can all change later emissions from the same slot. The
test checks every emission and final slot value, in order, after every
edit. Cross-slot reads or position-dependent transitions would invalidate
this shortcut.

## Competing repair

Save each event's incoming value. For each affected slot, the first removed
event supplies its boundary value. If none was removed, take the input of
the first surviving consumer or the slot's final value. Fold the inserted
events in order. Repair each surviving chain at its old positions, stopping
on equal input or equal output, then splice all columns together. An equal
output still requires updating the consumer's stored input.

For D affected slots, I inserted events and C surviving emissions whose
values change, this needs D + C forward byte searches. The submitted
method uses D reverse searches and D + I + C forward searches. Both can
scan long stretches of bytes. Saving D + I searches costs an extra input
column, its writes and its splice shifts. Both also materialize every
immutable snapshot. Those costs can outweigh the reduction in searches.

## Strongest challenge

One busy workstation has no unrelated slots to skip. If each job takes
at least one tick and job i is released by initial time plus i, induction
proves that no job waits for release. Prefix sums then give every finish
time. Checking inserted jobs suffices when surviving jobs do not shift
left. A violation or a left shift switches to general repair starting
with the current version. This specialization can lose when a tiny edit
near the end would otherwise require little replay.

Run `python3 -B check.py path/to/trial.py` with the inspected benchmark.
The comparison uses exact values and types. Search counts alone do not
establish a runtime advantage.
