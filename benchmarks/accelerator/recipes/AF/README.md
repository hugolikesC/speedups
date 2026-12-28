# Choosing scene changes for extra rehearsal

A stage manager has time to drill six scene changes across eight run-throughs. Each slot has a scheduled blackout window. After each revision, choose the slots with the greatest predicted overrun in seconds. A negative score means spare time. The list always contains exactly k slots, with earlier positions first on ties.

## From cues to slots

The input is `((k, sheets), frames)`. Each fixed cue sheet lists moves as `(crew, after, seconds)`. The two deck crews and the fly crew are numbered 0 through 2. Each crew works through its own moves in sheet order. A move can also wait for one earlier cue, numbered from one. Zero means no extra wait. Durations are positive integers. Each move starts when both waits have ended. The last crew to finish sets the sheet duration.

A row is `(slot, window, sheet_id)`. The opening frame lists all slots in order from zero. Later frames replace any subset in any order, once per slot. Sheet IDs index the fixed library. Windows are nonnegative seconds and k is between one and the number of slots.

The map uses only the sheet ID as its key. The same staging can take 70 seconds in two runs with windows of 60 and 80 seconds. Subtracting each window **after** mapping gives scores of +10 and −10 for distinct positions. The opening scores initialize the ranking. Each later batch supplies absolute score replacements. The answer contains one ordered tuple of slot IDs per frame.

## Work and limits

The ordinary implementation caches durations by sheet for this schedule and sorts all positions after each revision. The accelerator can share those durations and maintain the leaders through small edits. Local proposals adjust one run at a time. Turnover proposals revise windows and staging across many runs. Large edits can force fresh ranking work. For short sheets and small schedules, validating rows and maintaining the index can dominate the calculation.
