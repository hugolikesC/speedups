# Four studio faders in one dimmer word

A lighting editor stores a cue for four independent fixtures as eight uppercase hexadecimal digits. Each pair represents a fader position from 0 to 255. The playback interface accepts a single unsigned 32-bit integer with four linear drive levels. The first fader occupies the most significant byte. For example, `336699CC` represents faders at 20, 40, 60 and 80 percent. It produces levels 8, 29, 72 and 145, packed as `0x081D4891`.

The editor maps each fader to CIE lightness L on a scale from 0 to 100. All fixtures are assumed to give light output proportional to drive, with the same normalized response. This model omits fixture calibration and interactions between lights. For code c, the editor sets L equal to 100c / 255. It uses relative light output 27L / 24389 for L at most 8 and ((L + 16) / 116) cubed otherwise. The drive level is 255 times that fraction rounded to the nearest integer, with halves rounded up. The scalar implementation uses integer ratios throughout.

## Batch conversion

For a uniform batch, one calculation suffices. For fewer than 64 cues, the scalar path needs fewer than 256 channel conversions. A repetitive prefix can also trigger a count of distinct cues. If that count is below 64, each distinct cue is converted once and the values are looked up in request order.

For the bulk path, all four channels share a single table built within the call. The linear branch ends at code 20. Cancelling 20 from the numerator and denominator of the cubic ratio gives (5c + 204) / 1479 before cubing. The code decodes the concatenated hex digits once, translates each byte through the table, then unpacks consecutive groups of four bytes as big-endian unsigned integers. Fixed-width records preserve boundaries, leading zeros, duplicates and order.

The sample can miss repetition later in a batch or suggest needless grouping. Small batches pay for checking duplicates and the bulk path allocates buffers proportional to the input size. Both paths discard their working state after each call.

The synthetic cues start at a seed-dependent 32-bit word and advance by an odd step modulo 2 to the power 32. The step is relatively prime to the modulus, so the sequence visits every word before repeating. Conversion accepts any ordering of valid cues.
