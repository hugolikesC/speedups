# Estimate PCM storage from an export queue

A sound editor is reserving space for a batch of clips. Each printable
ASCII cue name describes the output format and one interval on the project
timeline. The result is a byte count for interleaved, uncompressed PCM.
Container headers, padding and other metadata are excluded.

For example, `048000x2x24@00_04_30_500-00_04_32_125` requests 48,000
sample frames per second, two channels and 24 packed bits per channel.
The interval lasts 1,625 milliseconds. Its 78,000 sample frames take
468,000 bytes at six bytes per frame.

## Boundary convention

The six-digit sample rate, one-digit channel count and two-digit bit
depth precede two fixed-width times in hours, minutes, seconds and
milliseconds. A sample frame belongs to a cue when its start time is at
or after the first boundary and strictly before the second. The project
sample grid starts at time zero.

The first frame at or after a boundary is its millisecond time times the
rate divided by 1,000, rounded up. Subtracting these two indices gives the
frame count. At 44,100 Hz the first millisecond contains 45 frames and
the next contains 44. Rounding each duration separately would overcount
adjacent clips.

## Batch conversion

The batch builds an ordered dictionary of distinct cues and shares rate
and byte calculations across equal format headers. Python reads the
underscore in `SS_mmm` as a digit separator, so a single integer conversion
produces milliseconds within the minute. The calculation subtracts the
starting whole minute from both timestamps. This moves each endpoint by
an identical integer number of sample frames at every integer rate and
preserves the difference of the rounded indices. A change of minute or
hour adds the corresponding difference to the end time.

Rates divisible by 1,000 give an exact byte count per millisecond. Other
rates retain both rounding steps. For distinct cues the dictionary values
already have input order. Repeated cues use the original sequence to
recover each position. Both dictionaries are local to one batch.

The fixed offsets assume valid cue names with the given field widths.
Small batches, many distinct headers or frequent hour crossings can leave
little work to save. Storage for the dictionaries grows with the number
of distinct cues and formats.

## Generated cases and checks

The generator advances start times by 13,007 milliseconds modulo 2 to the
power of 23. The odd step visits every residue before repeating, so the
first 8,192 cues have distinct starts for every seed. Even the longer
selections end within three hours and last under 1,023 seconds. The
largest rate is 192,000 Hz with at most six channels and four bytes per
channel, keeping every result below five billion bytes.

Run `python3 -B -bb check.py` for hand calculations, format checks,
independent sample counts, both full sets, permutations and mixed batches.
