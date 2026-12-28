# Checking deferred interval repairs on a packing line

Run `python3 -B audit.py /path/to/interval.py /path/to/candidate.py` with
two inspected, trusted Python modules. The script imports the supplied
files and checks each implementation separately against an independent
model. An incorrect answer or an exception terminates the check.

The ordinary case models a packing carousel with seven stations. Each
active instruction advances the carousel. One report emits the ordered
log of instruction positions, incoming stations, units and fragile flags.
A second report displays the last active instruction. That report can
legitimately return an existing immutable object, which exercises early
termination of tree repairs. Both items and contributions are unhashable
and reject comparisons. The model applies writes in order and plays
back each requested path, keeping the same position during a repetition.

The stress case uses a single station. Partial reads precede the first
write to exercise a change of block width. After clearing, the script
changes 16 positions in eight blocks including adjacent boundaries and
a short final block. Later writes cover half the positions, complete the
same set and then add a seventeenth point. This tests whether a saved gap
gets reused after the exact set of changed positions stops being valid.
Partial reads touch changed edges, followed by a change in a new block,
dense edits and duplicate writes that restore a previous object.

For very long repetitions the display model computes the final station
directly. A separate test increases capacity for five passes before it
levels off. An arithmetic series gives the total through 2⁶³−1 passes.
This checks the contribution even when many counts end in the same state.

## Scope

The run passed 1,142 operations per implementation, comprising 444 queries,
534 repetitions, 156 replacements and eight clears. It rechecked all 978
saved answers per implementation for exact types, values and order.

These are bounded examples. They do not exhaust the valid edit histories.
In particular, moving to a different block after many local changes can
force previously deferred repairs. The checks assess correctness and do
not measure that work.
