# Cue labels for a sound edit

A sound editor exporting a cue sheet needs the picture timecode at each sample marker. The inputs are zero-based sample offsets from a 48 kHz project. Picture and sound begin together at zero. Each output is the label of the frame containing that sample, in the form `HH:MM:SS;FF`. The calculation uses only project metadata.

The picture rate is exactly 30,000/1,001 frames per second. Frame numbering runs at nominal 30 frames per second. At each minute boundary except every tenth minute, the first two frame numbers are omitted. All frames are still present. For example, sample 2,882,879 has label `00:00:59;29` and the next sample has label `00:01:00;02`. Labels wrap after 24 timecode hours.

The synthetic catalogue places one marker in each successive two-second window relative to a seed-dependent origin. Each offset within its window is less than 96,000 samples, so the windows guarantee distinct positions. Even with 8,192 markers the last position is below five billion. The batch operation also accepts arbitrary order and repeated offsets.

## Two ways to assign a label

The single-marker conversion counts elapsed picture frames with integer division, adds the skipped label numbers, then divides into hours, minutes, seconds and frame numbers.

The batch conversion reduces the sample-to-frame ratio to 5/8,008. Each block of ten minutes contains 17,982 frames. The first minute has 1,800 frames and the remaining nine have 1,798 each. After the first minute, subtracting two from the block offset makes division by 1,798 give the minute within the block. Adding two to the remainder restores the numbering within that minute.

An all-equal batch needs one conversion. Otherwise an insertion-ordered dictionary groups equal sample offsets. For at least 16 distinct offsets the function builds the two-digit strings once and shares hour and minute prefixes within the call. Smaller sets use the single-marker formula. Unique inputs retain insertion order, and batches with duplicates use the original positions to recover every label.

Dictionary construction adds work for unique markers. Widely scattered cues may share few prefixes, and even the small formatting table can cost more than it saves on short lists. No tables or results survive a call.
