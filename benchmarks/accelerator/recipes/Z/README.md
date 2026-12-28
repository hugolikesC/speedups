# Rehearsal slots for frequent scene changes

A theatre wants four suggestions for what to practise during its evening
rehearsal. Each revision supplies a complete scene change sheet and any
replacements to the booking calendars. The board shows the four most
frequent move tags in order, each with the department responsible and the
earliest time the move can be rehearsed. These are independent options.
Choosing a slot would require a later booking update, so options can overlap.

## From cue sheet to rehearsal board

The theatre has a fixed catalogue of 15 tags, each with a department and a
practice duration. Each occurrence of a tag in the byte sheet counts once,
whether the instruction is to preset, reposition or strike the piece.
Tokens are maximal runs of ASCII letters, digits and underscores. Matching
is case sensitive. No tag starts with a digit, so a token like `9BRIDGE`
cannot count as `BRIDGE`. Sheets in this example use at least four distinct
catalogue tags. Ties follow catalogue order.

The payload contains the initial calendars and a sequence of frames. A frame
pairs a byte sheet with zero or more calendar replacements. A calendar is
a tuple of booked intervals in minutes after midnight, including the start
and excluding the end. Each replacement takes effect for that frame and
persists until changed again.

1. `words(vocabulary, 4)` accepts each complete sheet and returns four
   distinct catalogue indices. It can reuse counts outside an edited scene.
2. Those indices go directly to `watch`. Each request reads the stage
   calendar and its own department's calendar. Starting at 18:00, scan both
   sets of bookings in start order. Stop when the practice run fits before
   the next booking. Otherwise skip to the end of any booking that blocks
   the run. The result must finish by 21:00. A props booking can therefore
   change the bench proposal while leaving the arch proposal reusable.
3. `then` renders the window as a time range or returns `defer` if no gap
   fits. Different moves can share a rendered window. The board pairs each
   answer with its byte tag and department in frequency order.

## Where work can recur

The local stream revises individual scenes or calendars for one production.
The turnover stream switches productions and replaces every calendar.
Both send complete sheets. The direct implementation translates separators
to spaces, splits the sheet, counts tokens with `Counter`, sorts the catalogue
and runs the same scheduling rule for each selected move.

Even a one-scene edit can require comparing many bytes. New productions can
require full recounts, and four small calendar scans leave little work over
which to spread the cost of constructing indexes and tracking reads.
