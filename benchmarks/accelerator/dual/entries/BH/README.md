# Reusing a previous output position in a two-stage map

Consider packing tickets for cartons of twelve. The first stage extracts
the unit count from a ticket such as `A|13`. The second rounds the count
up to whole cartons. Tickets `A|13` and `E|13` can both use the first
answer of two cartons, even though each ticket has its own identifier.

## When to keep a table

Up to eight items take a direct path with no lookup tables. Empty and
singleton batches have separate returns. For the other short batches,
nested maps alternate the two callbacks. A result shorter than the
input signals that a callback raised StopIteration.

Longer batches start with no tables either. The first prepared value
whose exact type is int, str or bytes selects the type for a dictionary.
Each entry maps a prepared value to the position of its earlier result.
A hit copies that result without examining it. This works for zero,
False, None and unhashable outputs alike.

On the first hit, the mapper also checks whether the two original
items have the same eligible type and equal values. If so, it opens an
input dictionary for that type, letting later input hits skip both
callbacks. Otherwise the input dictionary stays disabled. In the ticket
example, the different identifiers give a reason to keep hashing only
the unit counts. The decision is a heuristic. A change in traffic or
in the dominant type can hide later opportunities.

## Bounds and failure handling

Each table admits just one exact built-in type. The mapper uses type
identity before any key operation, keeping strings and bytes apart even
when their hashes coincide. Other types pass through the corresponding
stage directly. Ordinary dictionary equality resolves collisions. On
a miss at 4,096 entries the affected table clears before insertion.
This can discard valuable hits in a cycling workload. Without repeats,
type checks and dictionary insertions can cost more than direct calls.

The tables are local to the call. Output positions refer only to
completed earlier items when read. A callback failure ends the call,
and its KeyError cannot be mistaken for a lookup miss. StopIteration
becomes RuntimeError in all paths.

Run `python3 -B -S -bb check.py` to check callback order, type changes,
hostile objects, collisions, capacity boundaries and independent jobs.
