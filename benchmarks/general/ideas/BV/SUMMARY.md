# Composing byte lookup tables across a batch of records

A catalog importer normalizes fixed-width product codes. It lowercases ASCII letters, maps several punctuation marks to hyphens, then replaces tabs and hyphens with spaces. The second stage turns an underscore into a hyphen. The third turns it into a space. Swapping those stages would leave a hyphen in the output.

The importer can calculate the final value of each possible byte once per batch. Applying that table to each record preserves the order of operations without constructing a copy of every field after every stage.

## How composition works

Each stage supplies a table of 256 bytes. For tables P then Q, use entry x of P as the index into Q to find the combined value for input x. Translating P through Q computes all 256 entries in one built-in call. Repeat with each remaining table in order. At every step, the table represents the entire sequence so far, including any rounding, clipping or merging of values.

The batch may be empty. Each record is a nonempty byte array, and all records use the same sequence of one or more tables. Inputs must stay unchanged during the call. Each output is a fresh mutable array in record order, even if the same input object appears twice. Only the final values are observable. The method cannot collapse consecutive spaces, expand one input into several bytes or make a decision based on a neighboring byte.

## Paying for setup

Let B be the number of records, N their total length in bytes and k the number of stages. The direct baseline applies the built-in translation k times per record. It produces k × N bytes across k × B result arrays. Composition starts with the first supplied table and creates k − 1 intermediate tables. Including the final records, that gives N + 256(k − 1) bytes across B + k − 1 arrays.

With multiple stages, both paths produce equal byte counts at 256 input bytes. The method composes above this threshold and uses the direct path on ties unless composition saves calls. Empty batches and single stages take the direct path.

A batch of at least 256 records needs no length checks because each record contributes at least one byte. For smaller batches, add the first length to the count of remaining records. If this lower bound is inconclusive, sum their actual lengths instead. At most 255 lengths are inspected. The combined table is local to the batch.

## What the demonstration counted

`experiment.py` checked complete outputs and counted the lengths of arrays returned by translation, including setup. For 1,024 eight-byte catalog fields and three stages, the direct path produced 24,576 bytes in 3,072 calls. Composition produced 512 setup bytes and 8,192 output bytes in 1,026 calls.

Four grayscale adjustments on one 65,536-byte image produced 262,144 direct bytes versus 66,304 with composition. Both paths made four calls. Three stages routing machine event codes to staffing categories across 64 records of 64 bytes each produced 12,288 direct bytes versus 4,608 with composition.

These are logical result sizes. They exclude allocator behavior, hardware memory traffic and the cost of converting other input formats. For one byte and 64 stages, the direct path produced 64 bytes and forced composition produced 16,129. Minimizing bytes can cost calls. For two stages and 255 one-byte records, the rule chose 510 bytes in 510 calls over 511 bytes in 256 calls.

## Maintaining a sequence after edits

`trial.py` extends composition to a binary tree of contiguous sections. Setup work and storage grow linearly with the number of stages. Replacing one stage requires recomposing at most one table per level. Repair can stop when a section's map is unchanged.

Three test programs update robot endpoints from every starting tile, recompute closing stock for every opening balance and redraw a sprite after edits to its palette swaps. An adverse case renders an archived sprite once, leaving no later edits to justify the tree's storage.
