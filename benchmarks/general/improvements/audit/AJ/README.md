# A short flat band can hide an entire repeating screen tile

A screening pass converts each input tone into a black or white pixel and
carries an integer residual to the next tone. The proposed method handles
a flat band before looking for a longer repeated word. A recurring flat
header can therefore restart two different optimizations on every tile,
even when the entire stream has the same entering state on every copy.

## A concrete input

Take 16 tones of 131 followed by 56 pairs of 1 and 253. The 128-byte tile
has mass 16 × 131 + 56 × 254 = 64 × 255. Every initial residual from 0 to
254 returns unchanged, with 64 white pixels per tile. The order of those
pixels still depends on the entering residual.

Repeat the tile 128 times, starting at residual 137. Each flat header
triggers a window of up to 4,096 bytes. The first strip consumes the 16
identical tones. The second strip computes another suffix before finding
that the next run is only one byte long. Processing then resumes at that
single tone. The periodic search sees the two-byte texture, which ends at
the next header. The column renderer builds a new ramp of residuals for
each such texture.

| Work on 16,384 input bytes | Count |
|---|---:|
| Calls to strip the front of a window | 256 |
| Sum of returned suffix lengths | 917,376 bytes |
| One ramp for flat bands | 65,025 bytes |
| Ramps for the two-tone textures | 1,860,480 bytes |
| Scalar input with the whole-tile check | 128 bytes |
| Shifted equality check for that tile | 16,256 bytes |

The audit records the two strip lengths per tile on a separate diagnostic
replay with a bytes subclass. For window length W they are W−16 and W−17,
with W capped at 4,096. The ramp sizes follow from the source. Each texture
has stride 254 and 56 rows, so its ramp has 255 × (⌊56 × 254 / 255⌋ + 2)
= 14,535 bytes. The two categories together account for 2,842,881 logical
bytes of suffixes and ramps. This counts lengths over the call. It does
not measure peak memory, physical copies, allocator behavior or time.
Fixed window and residue limits keep the work linear in the stream size.

## A bounded alternative

The audit tries a whole-stream certificate before expanding the first
flat band. Search once for a second occurrence of the first 24 bytes,
allowing a period up to 1,024 bytes and at most half the input. Require a
whole number of copies. Check the complete input shifted by the proposed
width against the prefix of the same length. Equality proves by induction
that every byte matches its counterpart in the first word.

Render one word and require its ending state to equal its starting state.
Determinism then gives identical ordered emissions on every copy. Multiply
the count and repeat the output bytes. The original fixed-chunk cache also
renders only 128 scalar bytes here because every chunk has the same key.
Both approaches still read the input and materialize every output byte.

An accidental earlier anchor can hide the true period. A single altered
byte near the end can cost nearly a full comparison before fallback, and
a changing state can waste one word of rendering. The audit always checks
the submitted calculation and separately checks each successful certificate.
An implementation could fall back to the submitted calculation on a miss.
For mixed streams another change would be to share the flat-band ramp with the column
renderer. At most 255 rows, a stride up to 254 and an initial residual up
to 254 give an exclusive slice stop of at most 65,024. The existing
65,025-byte ramp covers every column in this example and every legal
stride. It can stay local to one call.

The same scheduling issue arises in telemetry decoders when every record
starts with a run of zero padding. Consuming that padding first may break
alignment with repeated records. Whole-record reuse requires a complete
state check including any carried flags that affect later decoding.

## Reproduction and scope

Run `audit.py` with Python 3.10 or later and pass `trial.py` followed by
`improved.py`. The independent reference uses remaining frame capacity,
quote parity and differences between consecutive cumulative white counts.
Each reply must be a tuple containing two ordinary integers and exact
ordered bytes. The audit checks retained replies again after subsequent
calls.

The 5,906 jobs include 1,307 frame jobs, 2,069 exports and 2,530 screen
jobs. They cover all starting occupancies, short exhaustively enumerated
words, odd and even quote cycles, every residual stride, flat bands near
window boundaries, and edits to repeated inputs. The audit also checks
209 split points by passing the intermediate state forward, adding the
totals and concatenating the outputs. All compared replies matched for
the stated integer states and byte strings. The whole-tile certificate
applied to 297 jobs including split fragments. These generated cases
exercise boundaries and do not estimate the frequency of reuse in practice.
