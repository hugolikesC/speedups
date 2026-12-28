# Choosing scene changes for extra rehearsal

A revue has a short list of rehearsal slots. After each revision to the cue sheet, the stage manager wants up to k changes that need the most extra music. The reply for each session lists cue IDs and signed seconds of slack. Negative slack means the current bridge ends before the change finishes.

One crew moves a wagon off and another on in sequence. Each move takes the travel time through its selected wing plus handling time. The lighting fade runs in parallel with the two moves. Subtract the longer of the fade and the combined moves from the music bridge to get slack. The plan reserves five seconds before the next scene. Any shortfall requires whole eight-second loops of music.

Rank by descending loop count, breaking ties by position on the current rehearsal sheet. For example, slack of four seconds and slack of minus three seconds each require one loop. The earlier cue on the sheet wins that tie. Omit cues needing no extra music.

## Inputs

The payload pairs setup with a sequence of sessions. Setup contains wagon rows, cue rows and a positive k. A wagon row holds the wing selector, left travel, right travel and handling time. Wing 0 selects left and 1 selects right. A cue row holds the outgoing and incoming wagon IDs, fade time and initial bridge time.

Each session supplies wagon edits as triples of wagon ID, field index and replacement value, bridge edits as pairs of cue ID and replacement seconds, and an ordered list of at least k cue IDs. All IDs and field indices start at zero. Edits persist and take effect before the session. Times are nonnegative integer seconds. All query inputs and answers must fit in `[-10**18, 10**18]`.

## Sharing the work

Each cue query asks two lower-numbered wagon queries for move times. Each wagon reads its selector and only the chosen travel time plus handling. Several cues can share a wagon. Switching wings can preserve today's estimate while changing which future edits matter.

The ordered slack tuple feeds a map that calculates shortfalls. A second stage rounds them to loop counts. Equal slack values can share the conversion, and different slack values can yield the same shortfall. The top positions select the original cue IDs and exact slack. Filtering out zero scores afterwards is valid because every positive score ranks ahead of every zero.

Local sessions revisit a rehearsal sheet with isolated edits. Turnover sessions change the sheet, revise every wagon row and replace many bridges. The direct version calculates each move once per session and sorts only cues that need extra music. With short sheets and cheap arithmetic, query tracking, edit translation and ranking can cost more than this fresh calculation.
