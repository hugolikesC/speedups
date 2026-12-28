# A competing replay strategy

A historical read can share a dependency chain with later reads of the
same slot. The competitor sorts cuts from latest to earliest. Each read
opens a segment pointing to the next later unresolved read for that slot.
A replacement supplies a base for the entire chain. At the beginning of
the log, the initial value does the same. Each segment writes to its
original output position, preserving duplicate and unordered reads.

For tiles and parking, the segment stores edit arguments and applies them
oldest first. For menus, it records distinct commands newest first.
Six distinct commands make the segment independent of its previous menu,
so the entire chain can close without finding an explicit replacement.
This rule also works for other bounded lists of recent distinct items.

**The dense case challenges the submitted method's restart policy.** Its
24 reads allow 112 pending entries. Both slots are requested at cuts of
at least 184 and have no replacements. Their unresolved edits alone force
a restart and a forward pass. The competitor makes at most one reverse
pass and keeps at most six commands per open menu segment.

With Q reads and maximum cut M, the competitor uses O(Q log Q + M)
expected work for bounded values. Menu storage is O(Q). On long tile or
parking histories, retaining edits can cost O(Q + M) space. The submitted
bounded restart is preferable when that memory matters. Neither method
can generally skip a gap if a requested slot has no recent assignment.
Cross-slot dependencies invalidate this decomposition.

Run `python3 -B check.py PATH_TO_TRIAL` with the path to the reviewed
Python file. The checks compare complete ordered values and their types
against a forward replay.
