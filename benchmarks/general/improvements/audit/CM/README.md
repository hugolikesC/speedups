# When one changed byte hides a repeated frame

The detector searches for the first recurrence of a 64-byte anchor. A second copy of that anchor can be a header shared by two different records. Rejecting the false match is necessary. Moving forward by a fixed probe stride immediately afterward can cause the same false match at every probe.

## One edit, 64 untouched frames

Use two distinct bytes L and H. A 192-byte frame contains 63 L, 17 H, 63 L, one H and 48 L. The anchor is 63 L followed by H. The next copy starts at offset 80. The proposed 80-byte word fails because its last 16 bytes are H while the corresponding bytes after the second anchor are L. The correct next frame starts at offset 192. The detector advances 192 on failure, landing in the same phase again.

The audit starts with 65 identical frames. The long fallback search can recover the period because the beginning repeats. Change only the first L of the first frame to H. Its first anchor now contains H, 62 L and H. That sequence never occurs again. The long fallback therefore fails too. Even with 64 exact frames remaining, the entire input becomes one literal. The output is still correct.

A bounded alternative in `audit.py` tries one further occurrence of the same anchor after a failed whole-word check. It verifies every repeated word byte for byte and replays a run only if one whole word restores the incoming control, including types. Otherwise it executes the remainder directly. It handles one run, which suffices to isolate this effect. This is a diagnostic alternative for deterministic chunk consumers that can concatenate their outputs and add their totals.

The relay uses L and H equal to 0 and 1. The carton packer uses 1 and 32. The rasterizer uses 0 and 128. A frame ends with the relay at zero and off, and the packer holding 16 units. A clean raster frame adds 18 times 128, a multiple of 256, so it preserves any carry.

The following counts hold for a relay starting at zero and off, packing starting at fill 16 and rasterization starting at carry 255. Each input is 12,480 bytes.

| Frame edits | Bytes in one copy of each submitted factor | Retry searches | Bytes sent to the retry's direct loop | Verified bytes replayed |
| --- | ---: | ---: | ---: | ---: |
| None | 192 | 2 | 192 | 12,288 |
| First byte | 12,480 | 3 | 384 | 12,096 |
| First and last bytes | 12,480 | 3 | 576 | 11,904 |

For the single edit, the submitted detector makes 65 short searches and one long fallback search. The retry consumes the changed frame and one clean frame directly. With both edits it also processes the final damaged frame directly. All output bytes still have to be produced. The first numeric column measures the input representation. The last two describe execution by the diagnostic alternative. They exclude anchor comparisons, failed verification, slicing and output assembly. These are work counts only.

There is also a cost to demanding immediate control equality. Packing a clean stream from an empty carton leaves a fill of 16 after one frame. The retry correctly sends all 12,480 bytes through the direct loop, even though the submitted detector represents this stream with just 192 bytes. A practical change would retry only the failed anchor and retain the existing consumers, which already handle changes of state. More than one misleading candidate can still defeat the bounded retry.

## A separate cost after successful discovery

The packing test also builds a 16,384-item word and repeats it twice, starting with an empty carton. Each eight-byte record has a unique counter after a marker. All items weigh 17 through 32 units. The long search finds the word exactly. No two items fit together.

Let p be the word length. The first p cuts land after individual items and return to phase zero after visiting every phase. At that point the implementation holds a prefix list and a cut list of p + 1 entries each and a dictionary of p phases. There are p binary searches in the prefixes and one final binary search in the cuts. All search ranges have length 16,385, so each needs at least 14 comparisons under midpoint bisection. That gives at least 229,390 comparisons alongside prefix construction and dictionary operations. Direct packing tests capacity 32,768 times. Both must emit 32,767 fills. The counts describe different operations. The detector caps the periods it can discover, so this example is a large constant cost within its linear bound.

A sufficient guard is that the minimum item weight exceeds half the carton capacity. With an incoming fill, the first item either closes that carton or joins it. All subsequent items force a closure. Copy the intervening item bytes directly and leave the final carton open. The diagnostic guard scans the full input for its minimum. Once a run has been verified, a production version could test just one word and handle the open carton at each end. A minimum of 16 or less needs a general path because equality fits.

## Scope and checks

The same discovery issue can arise when parsing a sequence of records with repeated section headers. A changed file header can defeat prefix matching while every subsequent record still repeats. A second candidate is useful when records share headers and differ in their bodies. Safe replay still requires full byte verification, deterministic state transitions and output independent of absolute position. A parser that includes byte offsets would need to adjust those offsets on replay.

Run `audit.py` under Python 3.10 or later with the reviewed original and improved source files as its two arguments. The audit compares the direct and improved replies against an independent relay using clamped levels, a packer using remaining space and a rasterizer using differences in cumulative dot totals. It checks nested types, final controls, totals and all ordered bytes. Selected streams are also split near anchor and word boundaries and recombined.

The 5,794 synthetic jobs cover all seven-bit relay words from all twelve controls, every one- to three-item motif over weights 1, 16, 17 and 32 from all 33 fills, and four constant shades from every carry. They include empty inputs, irregular literal pixel streams through 65,536 bytes and the adversarial frames above. All 1,551 relay, 2,944 packing and 1,299 raster jobs agreed. The guard applied to 562 packing jobs. All 12,237 saved replies, including split results and diagnostic alternatives, passed rechecking. The tests cover selected families and leave other input patterns unproven.
