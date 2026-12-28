# Testing repeated byte expansion when several codes mean the same thing

The reviewed converter matched an independent encoder and the original direct method on 3,238 inputs. One limitation stands out. Changing a single palette index can cause the converter to expand an entire image again even when every emitted color stays identical.

## An edit invisible in the answer

The test palette has 256 entries in eight banks of 32. Each bank assigns the same colors in the same order. A scan repeats the 32 indices in the first bank 256 times and finishes with the first 17 indices. Replacing index 0 at position 4096 with index 32 changes a byte while preserving the color. A second variant changes banks on each row and uses the first bank only once.

The converter proposes a repetition from an exact byte match near the start. It verifies that disjoint copies of the unit fill the complete prefix, then converts the unit and the tail independently. This is sufficient to prove equality of all repeated records. The single edit breaks the prefix verification. Changing banks prevents the initial match entirely.

| Input | Codes passed to RGB expansion by the reviewed method | Codes passed by the demonstration |
| --- | ---: | ---: |
| Original scan | 49 | 32 |
| One equivalent edit | 8209 | 32 |
| Changing banks | 8209 | 32 |
| One color bit changed in the edited entry | 8209 | 8209 |
| Last pixel visibly changed | 8209 | 8209 |

Each answer occupies 24,627 bytes. The reviewed method's count is the length of its selected unit plus the length of its separate tail. On the original scan, both pieces meet the threshold for packing the full 256-entry palette. On the single equivalent edit, the converter checks an 8,192-byte prefix for repeats before falling back to all three color translations over 8,209 codes.

## A possible fallback for duplicate palettes

The demonstration maps each code to the first index with exactly the same color. Two inputs have the same representative precisely when they emit the same three bytes. It proposes a period of at most 256 from the first 512 translated codes. It then checks every translated block against repetitions of that unit. Full verification blocks contain a whole number of units, keeping their starting phase constant. A final partial block must match the expected prefix too.

Once verified, the full scan follows by concatenation. Expand the unit once and take the first three bytes per remaining pixel from that expansion for the tail. Fixed record width justifies this slice. One changed color bit or a mismatch at the very last pixel forces fallback.

This test counts expansion inputs only. The demonstration also builds the representative table, translates 512 probe bytes and translates up to another 8,209 bytes in blocks of at most 2,048. On the last-pixel change it does all 8,721 extra translations before the original conversion. Even on a successful match it must write the entire answer. For deployment, try this only after a raw repetition fails and when duplicate entries are plausible. An injective table cannot expose new periods this way. These counts establish no elapsed-time advantage.

The same test applies to printer label codes that have several aliases for the same byte sequence. The equality classes must use complete, context-independent records. With variable widths, the final prefix length must come from the encoded sizes of its records.

## Running the audit

Run `python3 -B audit.py trial.py improved.py` with the two inspected modules as arguments. The reference extracts color channels by shifts, constructs octal digits by division, splits signed samples by quotient and remainder, and emits base-128 digits arithmetically.

The checks include 256 independent combinations of eight equivalent edits. For counters, they exhaust all 1,296 four-byte words over six values covering padding, tag and escape interactions, both alone and repeated with a conflicting tail. Other cases exercise all byte values, empty data, calibration extremes, grayscale palettes, length thresholds, interior edits and periods through 257. The script checks the exact bytes type and every byte in order. It rechecks all 6,847 retained outputs in reverse job order, including 371 RGB demonstrations.
