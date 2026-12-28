# Auditing cached intervals with a ribbon printer

Run `python3 -B audit.py PATH_TO_INTERVAL_PY PATH_TO_CANDIDATE_PY` with trusted source files. A mismatch stops the script with a nonzero exit. Each engine receives the same 1,339 valid operations, comprising 910 queries, 377 repeats, 47 replacement batches and 5 clears.

## Ordinary proofing

Each print instruction rotates a ribbon and stamps a glyph. A proof records every absolute slot, resulting color, glyph and embossing flag in order. The oracle works directly from the edited instructions, carrying the running sum of turns. It never invokes the scanner or join. Both engines must match the entire proof, including exact integer and Boolean types. The script retains replies and checks them again after subsequent edits and engine release.

## Adversarial sequences

- A monochrome run permits extending a window on the left. With five colors, a new left edge can change all subsequent colors. The tests change both edges, cross block boundaries and revisit a partially filled last block. Duplicate edits, identity-only changes, empty operations and clears exercise invalidation.
- Another sequence shrinks the right endpoint across 575 distinct ranges sharing interior splits. It then changes a slot exactly beyond a prior endpoint and another just inside a previous range. This challenges eviction and reuse of overlapping summaries.
- Long rolls use a compact ordered summary of stamp count, ink load and its first moment along the roll. When two sections are joined, the right section moves by the length of the left one. Its first moment increases by that length times the right section’s load. The oracle instead sums each ribbon position over its arithmetic progression of visits. It checks counts through 2⁶³−1, repeated instruction objects at different offsets and edits to warm positions.

Both inputs and contributions are immutable wrappers that reject comparison and hashing. The five runs passed, including all 1,287 retained answers per engine.

## Limits

The candidate tracks one enclosing span for cached windows. An edit in the gap between two disjoint windows can discard both accurate answers. The audit checks this scenario for correctness only. These cases cover fixed layouts and deterministic callbacks with one or five states. They do not establish behavior for every possible transition system or invalid input.
