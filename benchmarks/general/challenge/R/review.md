# Editing byte rules without compiling every rule

The reviewed moving cursor is useful when edits stay close and the transformations compose. A balanced tree handles long jumps predictably. The competitor exploits stronger properties of these particular transformations. It starts cold, consumes one edit at a time and returns the initial bytes and every subsequent snapshot.

- **Key exchanges.** Keep the full permutation. On the left, the inverse prefix identifies the two input columns affected by a swap. Exchange the old pair to cancel it, then exchange the new pair. On the right, apply the same trick to the inverse permutation using the forward suffix. Build the inverse only upon the first right edit. The two cursors exclude their own slots and stay on opposite sides of a movable split, so editing at one cannot invalidate the other. An outward move over `n.bit_length()` rules sets the split midway between the old and new positions.
- **Stock.** A suffix acts as `clip(x + s, L, H)` with endpoint outputs `L,H`. Extending its input beyond 0–255 already gives constant ends. Prepending a clipped shift `d` therefore adds `d` to `s` and clips the two new endpoint outputs to the old interval. For a nonconstant tail, `H − 255 ≤ s ≤ L`. Padding each end with 510 copies covers both extreme shifts. Slicing gives the focused shift followed by the suffix.
- **Layers.** Keep eight bit planes before the focused rule and the eight single-bit responses of its suffix. The suffix distributes over XOR. A rule contributes its test plane times the toggle's response. Each plane has one low bit per byte lane, so the product cannot carry into another lane. XOR this contribution into the result without the focused rule. Saving overwritten cells also handles bit clears. For long inputs both stock and layers operate on the 256-symbol alphabet before translating the source.

## Work and limits

For seeds 1 and 2, the alternating key edits require 74 and 96 cursor steps. Each run starts with 64 scalar swaps, updates two pairs per edit and maintains the inverse after activation. It translates 4,606 source bytes. The reviewed cursor switches to its tree and translates 107,988 bytes including table compositions. Its fixed-tree control translates 94,462.

Translation volume alone misses real costs. Stock takes 112 and 107 slices of 256 bytes, plus ramp construction and scalar updates. Layers packs 17,424 output bytes per run and performs 166 and 160 packed integer products. All methods retain the complete answers. No elapsed-time conclusion follows.

**Three distant edit sites can defeat two cursors.** On 256 key rules, 64 edits alternating at 0 and 127 need 382 cursor steps after adapting the split. Cycling through 0, 127 and 255 for 66 edits needs 5,610 steps. Repeated jumps can cost linear work per change. The balanced tree needs only eight map compositions per update after setup. Arbitrary byte maps may lack all three algebraic shortcuts.

Run with Python 3.10+ and a trusted copy of the reviewed source.

```sh
python3 -B check.py ./trial.py
```

The check compares exact tuple and byte types and all ordered snapshots with an independent scalar rule oracle and all three submitted methods. It also checks online prefixes, saturation, clears, overlapping swaps and long inputs. Translation counts follow the actual edit positions and algorithm branches.
