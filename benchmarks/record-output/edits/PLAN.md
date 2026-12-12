# When a producer sends edits

A complete snapshot can be expensive to compare. Many producers already send insertions, changes and removals. Test the intermediate case where the client receives these edits but has no content IDs. Return the entire sorted JSON array followed by one LF after every edit.

A call supplies a dictionary of changed names and a tuple of names to remove. Deleting a missing name is harmless. Remove first, then apply replacements. Mutating a submitted object afterwards must leave the stored result unchanged. Keep the same payload limits, ASCII encoding and Unicode ordering as the [original comparison](../PLAN.md). The caller is responsible for a complete change feed.

Compare five candidates B to F with three alternatives. One keeps a dictionary and renders every row on each call. Another reuses the fixed layout on stable names and encodes every payload. The last assigns new version IDs to changed names and invokes the packaged SnapshotEncoder. All methods pay for processing edits, creating fresh state and emitting every byte. The two full-encoding methods borrow stable values in the test streams. They do not pay for copying mutable inputs, giving them an advantage over candidates that must survive caller mutation.

Derive feeds from consecutive full snapshots. A version replacement counts as an edit even when the serialized contents happen to coincide. Charge the first full snapshot. Separately report the cost of diffing complete version tables, which is excluded from native feed timing. Do not infer savings for an application without edit notifications.

These are familiar data. Use the original ten development streams to pick the lowest sum of per-stream medians among B through F, breaking ties alphabetically. Keep the choice on the 24 previously studied test streams. One warm pass precedes eight position-balanced rounds per stream. Use CPython 3.13 and a secondary CPython 3.15 run. Include a separate correctness audit with mutable inputs and adversarial names. The data are already known. This comparison isolates a change in the input contract.
