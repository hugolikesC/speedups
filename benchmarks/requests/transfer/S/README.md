# Icon preview edits

A pixel editor shows a 16×16 landscape badge with a sun, cloud and trail on a removable overlay. The editor alternates samples from an 8×8 thumbnail and an 8×8 magnifier. Four inspector requests also read the brush's source pixel, the display pixel under the cursor, an accent color and a thumbnail pixel. Two of these deliberately repeat earlier requests.

Run `python3 -B check.py` from this directory with Python 3.10 or newer. The single entry in `workload.cases(seed)` is `icon-preview-edits`. Unpack its value as `initial, count, compute, frames`. Pass the first three arguments to `workload.special` to create the direct evaluator. Its `apply(edits, requests)` method updates the inputs first and returns the ordered tuple of answers. An empty page still applies all edits.

## Schema

All pixel positions use row-major order. Every color is a packed integer in `0x000000…0xffffff`. RGB value zero means black. Palette index zero refers to the first color in the selected palette. A transparent pixel has value `None`.

| Input slots | Meaning |
| --- | --- |
| 0–255 and 256–511 | Base and overlay indices, each 0–15 or transparent |
| 512–527 and 528–543 | Day and night RGB palettes |
| 544 and 545 | Palette choice and overlay visibility, each 0 or 1 |
| 546 and 547 | Clockwise quarter turns from 0 to 3, and horizontal reflection 0 or 1 |

| Questions | Answer |
| --- | --- |
| 0–15 | Active palette entry |
| 16–271 | Source pixel after applying the overlay |
| 272–527 | Display pixel after reflection followed by rotation |
| 528–591 | Thumbnail pixel from an aligned 2×2 display block |

A visible, opaque overlay pixel replaces the base pixel. Transparent samples use palette entry 0 as a uniform matte only in the thumbnail. Each channel is averaged independently and half units round up.

## Direct method

Four buffers represent the current combinations of palette and overlay visibility. Each tracks which 2×2 blocks need repainting. A brush edit marks the affected block. A palette edit checks 64 ink masks in each of that theme's two buffers and marks blocks that used the entry, including the matte. Pending blocks are repaired when their view is selected. Each buffer holds 336 values, with no history of previous versions or pages.

Reflection and quarter turns permute whole 2×2 blocks. The mean of a block is independent of sample order, so the same symmetry can permute the already filtered thumbnail. Eight fixed index maps gather the requested colors, pixels and averages from the selected buffer. This shortcut depends on an even square canvas, aligned blocks and the uniform matte. Arbitrary angles and screen-space backgrounds need different handling.

## Evidence

Each run has eight editing sessions. After a brush and palette edit, the editor previews four controls, undoes all four and redoes the first two. The magnifier stays pinned during the comparison. The full thumbnail reaches every source pixel even when the magnifier shows only a crop.

Both tested seeds have 113 frames, including three edit-only frames, and 14,520 individual requests. A fresh memo per frame reaches 65,078 distinct frame/question pairs at maximum depth four. Across 48 rotation and reflection changes, 4,665 of 6,336 requested positions change for seed 1 and 4,605 for seed 2.

The checker compares every requested answer with recursive evaluation. It also checks all 592 questions against a separate renderer that moves source pixels forward and averages channels after rotation. Tests cover all 32 control combinations, hidden edits, transparency, duplicate requests and undo. No timings were taken.
