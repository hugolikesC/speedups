# Silence needed to align three audio clips

An audio editor tests exports of separate voice and room recordings
against a reference clip. All three start together. The first index selects
the reference duration from one through n grid intervals. The second and
third independently select voice and room durations up to that length,
including ties.

Each missing interval adds silent frames to the shorter recording. Multiply
the missing intervals by frames per interval, channel count and bytes per
sample. Voice is mono. Room audio has two or six channels. The seed selects
the common sample rate, grid spacing and sample widths.

The sum counts added PCM bytes across all export combinations. It assumes
each export stores its own uncompressed tracks. Headers, existing audio,
compression and shared storage are excluded. Very large grids test the
arithmetic beyond practical editing sessions.
