# Rehearsal monitor envelope

A sound operator compares automation plans for a stage monitor send. Each millisecond x contributes the square of its commanded linear gain in controller units. The total, in squared gain units times milliseconds, gives a budget for comparing rehearsals of equal duration.

The send opens from silence over 8 to 60 milliseconds and then holds steady. Rate and peak describe the half-gain setting used while the director speaks. Normal operation doubles the amplitude, so its contribution is four times as large. Both endpoints of the talkback cue count.

A separate mute overrides either setting. Its quadratic is negative strictly between the tick before the mute and the first tick back. A short rehearsal can round the mute to an empty interval.

The model omits waveform content and speaker response. It measures programmed gain only. The literal sum is for short runs.
