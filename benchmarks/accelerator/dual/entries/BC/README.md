# Pick one place to reuse work

A print queue converts each label count to a sheet count, then formats a
caption. With eight labels per sheet, orders for nine and twelve labels
both display `2 sheets`. The first conversion must run for each distinct
order size. The caption can be shared.

Batches of up to eight items run directly. For longer batches, the program
stores complete results by input if the first item is eligible and recurs
within the next seven positions. Otherwise the lookup happens after
preparation. A lazy map pulls one intermediate value at a time, so the
current result is resolved before the next preparation.

The first eligible key starts a dictionary. A second eligible type adds
an index of separate dictionaries. This keeps text and bytes apart and
lets the common single-type case use one table. Type checks use identity.
Only plain integers, strings and bytes can be keys. Other values bypass
the lookup, including subclasses with custom equality. Full dictionary
keys distinguish hash collisions. A private miss marker allows any result,
including `None` and `False`.

For prepared keys, the program looks for a hit over roughly the square
root of the batch size, with a minimum of eight positions. Every call
contributes to the answer. Without a hit, the program releases these
keys and processes the remaining requests directly. A hit keeps lookups
active. The tables admit at most 4096 distinct keys in total. Later misses
still compute the requested answer. All tables are local to the call.
The output list and final tuple each need one reference per position.

An isolated early repeat can select the less useful stage. Repetition can
also start too late, and cheap callbacks can cost less than the lookups.
Callback exceptions propagate. A callback `StopIteration` raises `RuntimeError`,
including when map ends early and the result count falls short. In that
case the original exception message is unavailable.
