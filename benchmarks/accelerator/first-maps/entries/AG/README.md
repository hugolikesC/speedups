# Four-zone studio light bar cues

A lighting desk exports one cue as 24 printable ASCII hex digits. Each group of six gives red, green and blue for one zone, in order from the left of the bar. The fixture expects a 12-byte packet with the same zone order and green first, then red, then blue.

The desk uses a square dimmer curve. For an input channel level x from 0 through 255, the output is the nearest integer to x squared divided by 255. Adding 127 before integer division gives that rounding exactly because the denominator is odd. For example, a zone written as `804020` has input levels 128, 64 and 32. The packet starts with bytes 16, 64 and 4 after dimming and exchanging red and green.

## Synthetic cues

Each generated cue is a gradient between two RGB endpoints. The middle zones interpolate each channel at one third and two thirds, rounded to the nearest integer. Each seed gets a separate block of 8,192 indices. An odd stride and a fixed offset permute the indices modulo 2 to the power 48. All allowed indices fit in 48 bits, so the six endpoint bytes never repeat. Both endpoints remain in the cue. The conversion also works for arbitrary four-zone colours, including uppercase hex.

## First batch

The scalar conversion decodes the cue and writes the twelve corrected channels directly. The batch version counts distinct cues in insertion order. A single repeated cue needs one conversion. Short batches compact any repetitions. Longer batches compact when this removes at least half the packets. For a compacted batch a lookup by the original keys restores every position, including duplicates.

With fewer than 256 channel values left to process, the scalar path avoids building a complete curve. Otherwise the batch builds a 256-byte translation table inside the call and decodes the joined hex input once. Byte translation applies the curve to all channels. Two strided assignments exchange red and green using the unchanged source for both reads. Every packet contains four complete triples, so the same strides apply across boundaries. Splitting into 12-byte records restores packet boundaries exactly.

Counting distinct inputs can add work on short or mostly unique batches. Bulk decoding needs temporary buffers, and compacting needs a result dictionary. The cutoffs are heuristics. There is no retained table or packet cache. All inputs must have the stated fixed width and valid hex digits.
