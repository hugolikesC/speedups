# Separated siblings in tree joins

A parent always comes before its children, but its descendants can be
scattered across the input. Two cases number the same tree differently.
Both must return the same three groups even though the branches use
identical keys for different weights.

One case gives two children a match each, yet no single parent row
satisfies both. Another keeps eight combinations whose weights cancel.
A late child can also remove a group after a different branch has
finished. The twelve-table case makes every choice valid and uses
duplicate rows to expose lost multiplicities. Its two groups sit at
opposite ends of the signed key range.
