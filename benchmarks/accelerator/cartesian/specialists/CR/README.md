# Flat-pack desk volume by separate table sums

This specialist assumes AA’s fixed expression. The tables in order contain tops (length L, width W, core, skin), legs (shaft, side, plate P, gauge), kits (three dimensions, box count) and padding (end E, edge F, face, divider). Set T to core plus twice skin and Z to twice face plus divider. The carton footprint A equals (L + 2E)(W + 2F).

The carton volume A(T + P + Z) loses the panel volume LWT. This leaves a rim (A − LW)T and two layers AP and AZ. Expanding the rim cancels the cubic top product. Each other product keeps dimensions from the same row together. For example, summing 2LFT uses twice the sum of LT times the sum of F.

Each combination also loses 4 × (shaft × side² + P² × gauge) and the product of all four kit fields. Missing factors contribute their table lengths, including any unused trailing tables. Each table needs at most one pass. A different formula requires a new derivation.
