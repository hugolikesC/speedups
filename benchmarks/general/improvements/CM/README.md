# Recovering repeated input across probe boundaries

A job supplies an initial control and a complete byte stream. The answer
contains the final control, a total and all output bytes in order. For example,
packing weights 20, 8, 7, 25, 2 from an empty carton closes cartons filled to
28 and 32, leaves 2 units in the open carton and wastes 4 units. Even a
perfect description of the repeating input has to preserve those boundaries.

The shared part of `improved` finds exact repeated words, including bytes
before the probe that discovered them. Three consumers turn these words
into output. The approach builds on exact cycle jumps and on the competing
method of factoring runs before executing them. Like the latter it uses a
relay fixed point, conservation of weight, modular periods and packed prefix
sums. The differences are how it recovers runs and how little event history
each consumer needs to generate.

## Two directions of evidence

1. Find a second copy of a 64-byte anchor at a distance p up to 1024.
   An overlapping match proves equality one period apart for 64 positions.
   If p exceeds 64, verify the entire second word separately.
2. Extend by aligned batches of copies. At the first short or unequal batch,
   compare equally long prefixes as big-endian integers with XOR. If the
   difference has b significant bits, the first unequal byte is exactly
   ceil(b / 8) bytes from the right, counting that byte. Zero means all
   compared bytes matched. The integer comparison spans at most 1024 bytes.
3. Look back up to 192 uncommitted bytes, comparing them with the bytes p
   places later. Each trailing zero byte of the XOR proves one more position
   has period p. Moving the left boundary may rotate the word. Read its
   bytes from the recovered boundary and emit only whole copies. Any leftover
   bytes remain pending.

Equality one period apart at every position in the combined interval implies
each byte equals the byte at the same offset in its first word. This proves
the replay even when a probe happens to land in the middle of a cycle.
A miss advances 192 bytes. After a match the next probe starts 32 bytes
beyond the verified end. A short separator may therefore disappear into the
lookback window, where the last actual mismatch identifies its end.

Each unresolved gap longer than 2048 bytes also gets a single search for
its initial half, capped at 16384 bytes, in the first two such lengths.
The match distance cannot exceed the anchor length, so overlap proves
at least two complete copies. This can recover large frames whose short
headers recur at misleading offsets. Every unsuccessful gap stays literal.

## Executing the words

**Relay.** Each binary sample moves the level by one within 0 through 5.
The entering level maps monotonically to an exiting level. Iterating a fixed
word therefore settles after at most five strict changes. Once the level
stays fixed, the active flag either survives or takes the value prescribed
by the last threshold crossing. A further pass suffices to confirm equality.
Multiply the tick and edge increments on a return. Rising and falling edges
always alternate, so the initial flag and total edge count specify the
entire log. There is no need to retain individual edge fragments.

**Packing.** For weights 1 through 32, build strictly increasing prefix
weights for one repeated word with total S. Every item boundary occurs at
a prefix plus a multiple of S. Starting from a cut at weight x, the next
cut is the greatest such boundary at most x + 32. Use division by S and
binary search on the prefixes. The first cut starts at minus the incoming
fill. If all remaining items fit, the last carton stays open.

Two real cuts at the same position modulo S leave identical future items
and an empty carton. The intervening fill bytes repeat. There are p distinct
positions for a p-item word, so at most p + 1 closure searches precede
exhaustion or a repeat. For a total weight T, only cuts through T − 1
close cartons. Divide the distance to this limit by the cycle weight and
locate the final partial cycle with one binary search on saved cuts. This
avoids processing the residual items again. Waste is closed capacity plus
final fill minus incoming fill and input weight.

**Raster.** A word of brightness S restores the carry after
256 / gcd(S, 256) copies. Generate at most one such orbit and take its
prefix for a partial repeat. For a constant shade and a long orbit, two
packed vectors built once per call hold all ones and the integers 1 to 256.
Scaling them by incoming carry and shade gives inclusive sums in 16-bit
digits. The largest is 255 + 256 × 255 = 65535.

For irregular spans, let X hold the shades in big-endian base B digits
with carry added to the first. Integer division of X × B by B − 1 gives
the packed inclusive sums. Expanding the geometric series adds shifted
copies of X. The fractional remainder equals the sum of digits divided by
B − 1. This is below one, and no prefix can overflow, with 16-bit digits
through 255 pixels or 24-bit digits through 65535 pixels. Longer spans
pass the low eight bits between chunks. Spans shorter than 32 use a loop.
Since each addition is below 256, bit eight of the sum toggles exactly on
an overflow. XOR with the preceding sums and a byte translation extract
the dot bytes. The last sum gives both the total and the remaining carry.

## Checks and limits

Run `python3 -B check.py trial.py competitor.py` with the two reference
modules as arguments. The checks compare complete nested replies and types
against direct execution, rebuild each input from its factors, and recheck
saved answers. The table counts the bytes in one copy of each emitted word,
including every literal byte. It compares the competing run factorization
with the bidirectional one on the two example seeds.

| Stream | Seed | Input bytes | Competing words | Recovered words | Output bytes |
| --- | ---: | ---: | ---: | ---: | ---: |
| Relay | 1 | 12609 | 113 | 73 | 4 |
| Packing | 1 | 12750 | 78 | 46 | 3984 |
| Raster | 1 | 12227 | 70 | 34 | 12227 |
| Mixed raster | 1 | 11617 | 7066 | 5877 | 11617 |
| Relay | 2 | 12871 | 111 | 71 | 378 |
| Packing | 2 | 13295 | 75 | 49 | 4310 |
| Raster | 2 | 12228 | 69 | 23 | 12228 |
| Mixed raster | 2 | 12018 | 7103 | 6233 | 12018 |

In three additional examples a 97-byte word restores its initial control
and occurs 64 times. Both the 128-byte cache and the short cycle probe
send all 6208 bytes into their kernels. The competing factorization emits
6208 literal bytes. The new one emits one 97-byte word with multiplicity
64. Even here, after anchor discovery the successful whole-word and batch
comparisons cover 6111 bytes. The three outputs require 128, 3968 and
6208 bytes respectively.

These counts measure representation size or kernel input. They exclude
search, failed comparisons, allocation, orbit expansion, arithmetic and
assembly. A 257-byte raster word repeated 259 times takes 65792 pixels
to restore the carry, almost the full 66563-pixel input. With fixed search
limits, local probes cover bounded windows, successful extensions advance
over disjoint regions and the longer searches cover disjoint gaps. Overall
work and worst-case temporary space are linear in input plus output size.

An adverse bank of eleven 128-byte blocks changes the successor of each
block between rounds. The aligned cache processes only 1408 of 12672 bytes
in its kernel. Both factorizations leave all 12672 bytes literal. Cache
reuse is more attractive there. Short runs can also spend more on indexing
carton cuts than on a direct loop. The checks establish no elapsed-time
advantage.

The same discovery step could feed a delimited text parser counting fields
in recurring templates. The parser would need to carry quote and escape
state across words. If outputs include absolute input offsets, each replay
must adjust those offsets. Repeating an unmodified output fragment is safe
only when the incoming control and bytes determine its complete meaning.
