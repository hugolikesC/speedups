# Tracking only the fields a calculation reads

A watched calculation might read a routing field and then read one of two
prices several times. A change to the unselected price cannot affect that
calculation. A routing change deserves a fresh evaluation even when both
prices happen to be equal. The next change must follow the new route.

## Recording and invalidation

Each stream copies its fields. The read callback is a dictionary lookup
with a missing-key handler that fetches and records the current value.
Repeated reads within one invocation use that same entry. The distinct
field names in first-read order become the key's subscription list, then
the temporary dictionary is cleared.

A reverse index maps fields to subscribed source keys. An update compares
absolute replacements with current values and unions the readers of fields
that actually changed. This completes before any callback runs. A cached
key outside that union is safe by induction over its reads. Its first
read still gives the same value. Given identical earlier replies, its next
read and reply are identical too. Determinism then gives the same result.
Keys with no reads have no subscriptions.

Each affected key still needed by the frame is evaluated once. Old edges
stay available during reevaluation, even across a reorder. If the trace
matches, its edges are already correct. If the route changes, replace the
edges even when the final value stays the same. Remove unused invalidated
keys and their edges. The second stage has a separate cache by raw score
because it has no access to fields.

## Ordered and ranked replies

A retained frame with the same ordered items can return its immutable reply
when no visible result changes. A position index built on the first relevant
update maps repeated keys to all their occurrences. Full replies copy the
old tuple through a list and patch those positions that changed.

For a short ranked list, use the old kth score and position as a boundary.
Keep the old winners and consider changed keys that could reach the boundary.
At most the first k occurrences of one key can win because all later copies
lose the tie. Sort candidates by position, then stably by decreasing score.
Accept the result only if its kth entry still meets the old boundary,
including the position tie rule. An unchanged outsider was already below
that boundary. An omitted changed position either falls below it or has
k earlier equal copies. Neither can displace a returned winner. A fallen
boundary or large candidate set triggers a fresh full ranking. New orders
also rank from scratch. Plain streams use the same value and ranking paths
without recording reads.

## Bounds and trade-offs

For capacity C and F fields, retained storage has at most C source keys,
C raw score keys, one ordered frame of length at most C, and one forward
and reverse edge per distinct subscribed key-field pair. At most C times F
pairs can exist. Oversized frames keep no order. They protect requested
cache hits, admit new keys while space remains and share other results only
within that frame. Post cache overflow keeps a recent subset in insertion
order. Zero capacity retains only fields and fixed configuration.

With expected constant-time dictionary operations, invalidation visits
the replacements and their changed reader lists. Recalculation pays for
callbacks and distinct traced fields. A route change or eviction also
visits the old subscriptions. Comparing equal item tuples can cost a full
scan. For n positions, a new full reply costs linear assembly and stable
ranking costs at most O(n log n). A successful repair sorts only its
candidates. Temporary storage can include n distinct keys, their raw
scores and the current reply. Integer hashing, comparison and callback
arithmetic also depend on operand size.

The most transferable step is to separate refreshing dependencies from
propagating changed output values. This avoids rebuilding unchanged routes
and lets a many-to-one transformation stop a downstream update. Frequent
route changes, high fan-out fields, large reorders or cheap one-use keys
can make the recording and indexing overhead outweigh the work avoided.

Run `python3 -B check.py` for hand examples and seeded differential tests
against direct evaluation. The checks include equal-valued route switches,
duplicate positions, changing orders, empty frames, large signed integers,
retained answers and exact agreement of both directions of the read index.
