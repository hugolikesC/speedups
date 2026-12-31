# Extra outgoing link checks by directory

Solve receives folders first and traffic second. For each pair with equal directory IDs in field zero, it adds `page[2] * (folder[1] - 1)`. Repeated rows contribute separately, so each folder row gets its own subtraction.

The shorter table supplies a sum per directory. ID ranges covering at most four slots per input row use an array indexed from the smallest ID. Wider ranges use a map. One scan of the other table multiplies each row’s factor by the matching sum. Expected time is linear in both lengths combined. Storage is proportional to the shorter length.

Each grouped sum has magnitude at most 16,384 × 1,000,001. A single pair contributes at most 1,000,001,000,000 in magnitude. Blocks cover at most 9,223,362 possible pairs each, so every product and partial sum within a block fits signed 64 bits. The solver combines blocks with `math/big`. For a single directory it multiplies two grouped sums directly with `math/big`.
