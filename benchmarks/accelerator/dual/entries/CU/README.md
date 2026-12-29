# Choosing where to reuse a two-stage map

Consider a catalogue that displays a collection heading for each file.
Preparation extracts the first path component. Finishing turns the slug
into a display name. Both `print-room/inks` and `print-room/paper` produce
`Print Room`. A repeated path can skip both callbacks, while a new path
in the same collection can skip the heading formatter.

## Decisions during a request

Fewer than 32 items go through two nested maps directly. Otherwise each
window starts with up to 32 ordinary positions evaluated with both caches.
These results go straight into the output. A hit on at least one eighth of
the probe positions selects full input reuse for the rest of the window.
If only the prepared values meet that threshold, the inner map prepares
each item and the outer map looks up its result. With neither signal,
both maps run directly. The counts come from actual lookups. No position
is evaluated in advance or called again to estimate cost.

Windows start at four probe lengths and double up to 1024 positions. This
limits the fraction spent probing a long stream of distinct keys while
giving later repetitions another chance. The threshold is a heuristic.
A short burst can select unnecessary hashing, and a pattern that skips
the probes can go undetected. Setup and dictionary accesses may outweigh
the work saved for cheap callbacks.

## Safe lookups and failures

Each stage stores final answers in separate dictionaries for exact
integers, strings and bytes. Other types bypass that lookup. This keeps
booleans and subclasses out and avoids comparing bytes with text. The
dictionaries handle hash collisions by equality within one type. Membership
works even for answers such as `None` and `False`. Each stage clears its
three dictionaries together before inserting a 4097th distinct key.
Clearing can discard useful answers. The output list and final tuple
grow with the batch, and temporary slices fit within one window.

After an entire probe hits the input cache, the routine checks the type
of every remaining key in that window. If all match the last active
dictionary, a built-in map reads answers directly. Only that dictionary
lookup runs inside the handler for a missing key. On a miss, the output
length identifies the first unresolved item, where a fresh short window
starts. A callback raising `KeyError` always propagates.

Nested maps finish each item before requesting the next. A callback raising
`StopIteration` can end a map early. Each callback-driven segment checks its
output length before starting another segment and raises `RuntimeError` on
a short result. Other errors propagate immediately.
