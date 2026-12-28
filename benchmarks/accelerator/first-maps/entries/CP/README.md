# Locating waveform overview records

A sound editor needs to locate the overview records under a set of edit
markers. Each input is a zero-based sample frame on a 44,100 Hz source
timeline. The project runs at 48,000 Hz and the two timelines share an
origin. The result is a byte offset in a hypothetical overview file. The
calculation uses only marker metadata.

The editor rounds the marker to the nearest project frame, breaking ties
upward. Each 10 ms display column covers 480 project frames. The file begins
with 64 bytes. Each page has a 32-byte header and 256 records of eight bytes
each, enough for two 16-bit extrema per stereo channel. For example, source
frame 112895 selects the last record of the first page at byte 2136. Frame
112896 selects the first record of the next page at byte 2176.

## First-batch shortcut

Write the source frame as 441q + r with 0 through 440 as possible remainders.
The exact project position is 480q + 480r/441. The final term rounds to at
most 479, so the column is exactly q. Starting at byte 96, skip eight bytes
per previous column and another 32 bytes per complete group of 256 columns.
This eliminates the intermediate frame conversion and page-relative slot.
It depends on the rates, rounding rule and aligned origins. At a 96,000 Hz
source rate, for instance, frame 959 rounds up to project frame 480, crossing
the column boundary early.

For 64 or more markers, the batch routine inspects 16 values at each end.
If these contain at most 12 distinct values it builds a temporary dictionary.
A uniform batch needs only one result. With at most one distinct marker per
three inputs on average, it fills the dictionary once per key and gathers
offsets in input order. Other batches use a direct loop. The thresholds are
heuristics. Repeated ends can waste a dictionary allocation on a mostly
distinct middle, and distinct ends can hide a repeated middle. The sample
never determines an answer. For small batches even list construction and
conversion to a tuple can outweigh the arithmetic saved.

## Input coverage

The generator places one marker in each disjoint three-second window with
a deterministic variation in position. Its first frame is the seed times
1009 modulo 2 to the power 30. The odd multiplier permutes that range.
Even 8192 windows end below 2.2 billion frames. The calculation accepts any
integer frame from zero through one trillion and produces offsets below
20 billion bytes. The checks include both ends of this range, whole columns
around page breaks, mixed and repeated batches, and a rational arithmetic
reference for nearest-frame rounding.
