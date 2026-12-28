# Choosing scene changes for the next rehearsal

A theatre reserves four extra drills for scene changes that run furthest over their allotted time. Each revision supplies an ordered tuple of complete rehearsal logs, one per short play. Each drill points back to the current sheet so the stage manager can open the relevant entry.

A record occupies a line such as `Change A01 target 30s runs 37/42/25s`. The cue code is one uppercase ASCII letter and two digits. The target and three observed durations are positive whole seconds with one to three digits and no leading zeros. Spaces and punctuation follow the example. Logs use LF line endings and may omit the final newline. Notes, commented lines and entries with trailing annotations do not qualify. Each revision needs at least four records overall.

Use the median of the three runs to limit the effect of a single unusual take. Subtract the target, then round the signed difference up to the next five-second scheduling band. The example has a median of 37 and an overrun of 7, placing it in band 2. An overrun of 9 is in the same band. Early finishes can have negative bands. The four highest bands win, with ties resolved by sheet order and then appearance within the sheet.

Each reply lists the zero-based sheet index, half-open character span of the full record and cue code for each drill. Repeated occurrences stay distinct.

## Combining search and ranking

The ordinary Python path scans each log with a multiline expression and uses a stable sort. The integrated path passes each revision to one search object. It flattens the matches in document order and passes only the four captured duration strings to the mapping stage. The next stage converts overruns to bands, and the ranking stage selects four positions. Those positions index the current matches. A note edit can shift the correct character span without changing a single duration.

In the local stream one play receives new observations or a revised note while the other logs remain unchanged. Search can reuse complete sheets. Identical duration tuples also share calculations across different cues. In the turnover stream the programme visits new venues and all logs receive fresh observations. Document hashing, storing captures, converting them to tuples and maintaining a ranking can then cost more than a fresh scan and sort.
