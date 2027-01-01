# Audit of editable display palettes

Run `python3 -B audit.py path/to/interval.py path/to/candidate.py` with
reviewed copies of both modules. A mismatch raises an error and stops the
check. Python 3.10 or later suffices.

A preview applies an ordered list of effects to eight shades. An effect can
shift or mirror the palette, fade each shade by one step, fill all shades
with one tone or leave them unchanged. A separate pattern phase may advance
even when no shade changes. The absolute position of an effect matters.
Joining two results applies the second palette to the first.

The oracle follows each original pixel separately. For a repeated command
it squares a table of all possible phase and pixel pairs at the same position.
It checks the final phase and the entire palette, including exact types.
Both inputs and contributions are opaque objects that reject comparison
and hashing. Each example runs with fresh results and again with shared
immutable objects, including identical commands at different positions.

- The ordinary preview mixes edits, repeated effects, clears and overlapping
  windows. One right block advances the phase by six while preserving every
  shade. Reusing the left palette must still return the right exit phase.
- The adverse preview edits adjacent blocks at different depths after many
  overlapping reads. A later fill can hide an earlier correction. Reading
  only part of a changed path and then removing the fill can expose a stale
  parent. The trace also changes a position twice in one batch, reaches the
  clipped final block and revisits long repetitions after replacements.

The two engines each matched the oracle on 258 queries, 792 repetitions,
96 replacement batches and 8 clears. All 1,050 returned pairs per engine
were checked again after subsequent operations. These finite examples cover
one family of palette transformations. They do not establish correctness
for every associative operation. A workload returning fresh objects can
also lose opportunities to stop a repair early even if the colors agree.
