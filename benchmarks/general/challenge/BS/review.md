# When to check edit permissions

The competitor leaves permissions as bytes. For a long row it packs only
the two versions, marks every difference and checks the gate at those
offsets. This avoids converting and expanding the gate. Each validation
loop specializes once per row. Proofreading uses a 256-entry ASCII class
table.

For rows of at most 96 bytes, or at least 12 changes in the first 96
positions, it visits every unlocked position with `itertools.compress`.
Rewriting an identical byte has no effect under any of these three rules.
This shortcut depends on pure, independent, fixed-width updates. It would
need revision for edits with side effects, insertions or validation errors
on unchanged values.

**The key risk is the number of locked changes.** Early masking can reject
a row with no eligible changes before creating the result buffer. Late
filtering has to locate each difference, even if all changes are locked.
Conversely, a sparse proposal on a mostly open row can make packing the
entire permission array unnecessary. A quiet prefix followed by a dense
tail can also mislead the competitor. Both strategies require linear
native work and up to linear scratch space in the widest row. Their
relative cost depends on both proposal density and gate selectivity.
