# Cue markers on a sound editing timeline

An editor imports cue positions from a video timeline and needs the nearest
sample position in the sound project. The origin of both timelines is zero.
The input contains only marker metadata. No audio is involved.

A record such as `00:00:00:01@24/44100` gives hours, minutes, seconds and
a frame within the second, followed by frames per second and samples per
second. Each time field has two decimal digits. The supported frame rates
are 24, 25 and 30 with consecutive frame numbering. The sample rates are
44100, 48000 and 96000. Rounding goes to the later sample on an exact tie.
For example, one frame at 24 frames per second and 44100 samples per second
lands at sample 1837.5, so the result is 1838.

## Why separate the fields

The single-marker conversion counts elapsed frames and rescales that count.
The batch version uses the fact that each whole second contributes an exact
integer number of samples. It can round the fractional second separately.

The first five characters give the minute's start in whole seconds. The
suffix beginning at the frame field determines the sample rate and the
rounded offset within a second. Two local dictionaries share these parts
across otherwise distinct markers. Including both rates in the suffix keeps
mixed projects separate. Each marker contributes its own seconds field.
The function preserves input order.

A scan counts copies of the middle marker. A uniform batch needs just one
conversion. Other batches shorter than eight use the single-marker path.
For larger batches a repeated middle marker enables a local cache of complete
answers as well. This probe can miss repetition elsewhere or allocate an
unhelpful cache. Short jobs with many different minutes and rates can spend
more work on slices and dictionaries than on parsing. All tables are local
to the call and grow at most linearly with the input.

## Synthetic markers

The seed determines the project clocks, start and position within each
successive three-second window. The windows are disjoint, so even 8192
markers have distinct times. Starting before hour 12 leaves room for all
windows within one day. Even a full day at 96000 samples per second spans
only 8294400000 samples.
