# Bulk lookup with two sampling strides

Tiny batches use nested maps. Larger batches check raw and prepared keys
separately. Uniform keys need one evaluation. For repeats, map, zip and
dictionary update fill an ordered table once per distinct key. Bulk lookup
restores positions. Final values are never keys. Recurring prepared keys
can spare expensive formatting. Storage is linear.

For long sequences, the sample includes both ends and uses consecutive
strides near the square root of the length. This avoids sampling just one
grid column. For any period p, let j be the first sampled index at least
p. No gap exceeds the sampled prefix length, so j minus p is also sampled.
A strict period therefore exposes a repeat.

Irregular repeats can escape detection. With inputs 0 through 4095,
preparation modulo 4095 and absolute value as the final operation, matching
endpoints trigger a full table to save one cheap call.
