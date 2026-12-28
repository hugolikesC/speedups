# Planning signs for a public garden preview

A garden assigns plant exhibits to walks. The print desk needs the number of missing cards for each walk. A mounting crew has room for at most k jobs before opening and needs the most important ready signs in order. Each edit produces a new proposal. Reading a proposal consumes no cards or mounting slots.

## Input and reply

The payload is `((k, initial, exhibits), frames)`. An exhibit's position in the registration table is its ID. Each row gives its walk number and priority from 1 to 4. On a walk, registration order determines both bay order and print order.

Each walk starts with `(rail sections, map bays, printed cards)`. A section provides four bays. Route maps take the end bays. The remaining space, bounded between zero and the walk's exhibit count, goes to the first exhibits in order. For example, two sections with two map bays leave space for six exhibits. If the walk has eight exhibits and four printed cards, it needs two more cards and the first four signs can be mounted.

A frame contains absolute replacements `(walk, column, value)` with zero-based indices, at most one per cell. Counts are nonnegative and all graph inputs and results fit signed 64-bit integers. The fixed table has at least k entries and k is positive. Every frame returns the tuple of print shortfalls by walk and the tuple of chosen IDs. Higher priorities win, with earlier registrations winning ties.

## Connecting the operations

The graph computes each walk's allocated space, ready count and print shortfall. The ready count is the smaller of the space and the number of printed cards. The initial counts determine the score table for `rank`. A ready sign scores its priority. Others score −1. Moving a walk's ready boundary changes just the IDs between its old and new positions. Those disjoint slices supply one batch of score replacements. Trimming the ranking to the total ready count removes any unavailable signs.

The local stream revises a few walks at a time. The turnover stream replaces whole layouts and dated print runs for successive events. Both start from the same registration table and opening draft.

The ordinary implementation sorts the fixed priorities once and scans that order until it finds k eligible signs or runs out. This can be inexpensive when most early candidates qualify. The integrated version can reuse unchanged graph branches and ranking entries. It still builds both structures and reads every walk's outputs each frame. Large shifts in bay assignments can require many score replacements and a fresh ranking.
