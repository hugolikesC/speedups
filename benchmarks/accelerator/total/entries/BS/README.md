# Reusing distant repeats at either stage

A search for the next occurrence of the key one quarter into a sequence
suggests a period. The algorithm verifies every position before using
just one period. For scattered repeats, an insertion-ordered dictionary
can reduce the work to one call per distinct key. The table is used only
if it removes at least an eighth of the positions.

The same reduction applies independently to the prepared values. This
can save work even when every original key differs. Homogeneous primitive
keys and pure, total callbacks make both reductions safe. Results expand
in reverse stage order by repeating a prefix, including any partial copy,
or gathering answers by key.

Sampling can miss repeats. In 1,000 otherwise distinct integers, repeating
only the quarter-position key beside itself can trigger two discarded
tables when preparation preserves the input. Neither callback saves work.
