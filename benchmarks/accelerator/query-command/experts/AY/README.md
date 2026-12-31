# Source lines visited during a link audit

Each matching pair contributes the page’s line count in field 3 times the outgoing link count in field 2. Field 0 identifies the document in both tables.

Identical, strictly increasing ID sequences allow one multiplication per position. Otherwise the solver groups the shorter table by ID and multiplies each row in the longer table by its matching sum. This preserves duplicates on both sides. Narrow ID ranges use an offset array. Wider ranges use a hash map. Singletons and tiny inputs skip indexing. Expected time is linear in the combined row count, with auxiliary space linear in the shorter table.

Each group sum has magnitude at most 16,384,000,000. Each raw pair contributes at most a trillion in magnitude. Direct paths cover at most 16,384 pairs. Indexed scans limit each block to 9,223,372 possible pairs, so every partial sum fits signed 64 bits. The solver combines blocks with arbitrary precision even when later blocks cancel earlier ones.
