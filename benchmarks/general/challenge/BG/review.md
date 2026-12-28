# Reusing a growing suffix

A repeated opening correction followed by an append is a particularly
favorable case for transition caching. The main question is how many
different states actually affect the unchanged suffix.

The competitor keeps a flat list, one unchanged prefix result, a mutable
middle, and one suffix. For up to 16 entering states it saves the number
of suffix items consumed and the resulting state. Editing the middle can
shift the suffix without changing these relative offsets. An append
extends each saved computation only when it is next needed. An edit
inside the suffix starts a new suffix and discards the old transitions.

Field parsing requires only the two control flags as a key. Restore the
incoming field count by addition and carry in the old width only if the
suffix started no new field. Inventory decisions depend on available
stock, with missed units added separately. An extra receipt cannot undo
a fully served ledger starting at nonnegative stock. Pixel blending needs
all three channels. Each stroke still rounds independently, using the
integer identity `old + ((paint - old) * alpha + 127) // 255`.

**The strongest threat to transfer is lack of state recurrence.** Even
unchanged input can require a new computation after every correction.
Scattered edits also destroy suffix history. In that regime the list can
move O(N) references and the preview can revisit O(N) items, with extra
slicing and bookkeeping. Multiple surviving pieces can be preferable
when edits alternate between distant regions. A direct replay remains
an important control. Any observed difference here can also reflect the
specialized kernels and reduced cache keys.

Run `python3 -B check.py /path/to/trial.py` with the reviewed target.
It compares every reply, final sequence and nested type, then rechecks
saved replies after further calls.
