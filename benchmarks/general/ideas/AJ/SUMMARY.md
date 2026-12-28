# Replaying state cycles in a stream of repeated actions

Consider a parser reading the row 5,"red,blue",19 followed by a line feed. The comma inside the quotes belongs to the middle field. The parser counts three field endings, emits one line feed and returns to its starting state outside quotes. If the next 16 bytes repeat that row exactly, we can account for the next three fields and append another line feed without running the parser on each byte.

The same reasoning applies to any deterministic finite-state transducer with an additive counter and ordered byte output. Each input byte and the current control state must fully determine the next state, the signed integer increment and the bytes emitted. The counter starts at zero and uses exact arithmetic. A step cannot read that counter or the output history, perform external actions or depend on hidden state. If a device emits a marker every hundredth step, include the position modulo 100 in its control state. Otherwise a silent interval could replay across a required marker.

## Finding a cycle

The original algorithm in `experiment.py` takes a complete immutable byte string. For inputs of at least 80 bytes it allocates 256 checkpoint slots. It probes at 16-byte boundaries, using the current control state and next byte to select a slot. It reads the previous record and saves the current position, state, total and output length. Collisions can evict useful records. To accept a match, the algorithm requires equal control states and compares the entire previous interval with the next input bytes.

Every four ordinary transitions earn one byte of comparison allowance, capped at 2,048. Each initial comparison must fit the allowance and clears it even on failure. If a sampled loop keeps its slot and no other trials intervene, four passes can fund a check of the fifth. Across the job the sum of initial comparison lengths cannot exceed a quarter of the number of ordinary transitions.

Once a copy matches, the algorithm tests progressively larger groups of copies, up to 2,048 bytes per comparison. At the first mismatch, it bisects the failed span to find the last complete copy. Each verified copy follows the same path back to the same state. Multiply the counter change since the checkpoint by the number of extra copies, add it to the running total and repeat the saved output suffix in order. Process any partial copy normally.

## What the checks show

The direct loop calls the transition function once per byte. On 32,768 bytes of repeated rows it made 32,768 calls. Replay made 64 calls and five checkpoint probes. The initial comparison covered 16 bytes and extensions covered 32,688. Both produced 2,048 output bytes. The checks compared the complete output, final control state and total.

In a packing simulation, alternating repeated and unrelated orders left 22,576 of 32,768 calls. With wholly unrelated orders, all 32,768 calls remained, plus 2,048 probes. A 32,768-byte decoy changed the last byte in each 2,048-byte window. With the allowance, three failed comparisons requested 6,144 bytes. Without it, 1,793 requested 3,672,064 bytes. These lengths bound logical comparisons. Early exits can reduce actual reads.

The method still pays for input checks, checkpoint updates and output copies. Dense output alone requires linear work. On 32,768 identical grayscale pixels, both versions wrote 32,768 bytes. Replay copied another 2,064 bytes into temporary buffers. Short bursts, periods beyond the window and long control cycles can defeat discovery.

## Other applications

The tests in `trial.py` look for a repeated byte sequence first, then check for recurring control at its boundaries. They pack messages into 255-byte frames, convert unquoted commas to tabs and render a tiled grayscale ramp as binary pixels. The adverse case uses short bands of constant brightness. Identical input pixels can leave different residual errors, so the renderer must track the error before replaying a pattern.
