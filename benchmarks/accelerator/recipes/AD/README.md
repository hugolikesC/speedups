# Revising a theatre rehearsal schedule

A stage manager revises a day of rehearsals while the scenes stay in the same order. Each frame supplies a complete tuple of byte cards, one per scene. The reply for each frame is a flat tuple of ready, start and wrap minutes for each scene in order. All times are offsets from the opening of the rehearsal room.

Each card contains notes and exactly one scheduling line like this one.

```
RUN earliest=025 takes=2 minutes=6 deck=4 light=1
```

The five fields appear in this order, separated by spaces. The earliest call uses one to four digits. Take count and minutes per take are positive one or two digit numbers without leading zeros. Deck and lighting times are nonnegative one or two digit numbers. The line can end with LF, CRLF or the end of the card. A stream has a fixed positive number of scenes and all calculated times must fit signed 64-bit integers.

Deck and lighting work begin together at the preceding wrap, or minute zero for the first scene. The room is ready when both finish. Start at the next multiple of five at or after both readiness and the earliest call. Allow one minute between takes. If the previous scene wraps at minute 18, the example above gives readiness at 22, a start at 25 and a wrap at 38. Changing the light time to three minutes leaves all three times intact.

## Two calculation paths

The direct calculation compiles a bytes expression, searches each card once and walks the schedule from the beginning. The integrated calculation passes complete cards through `search` and uses the five captured fields as inputs to a calculation graph. It compiles the graph on the first frame. Later frames send changed fields together, so edits to notes alone require no graph replacements.

Separate nodes compute the changeover, readiness, start, duration and wrap. A change to the shorter setup task may leave the changeover unchanged. A later ready time may still fit the same call slot. In either case the graph can stop propagating that change. Each wrap feeds the following scene.

The local stream revises one field or note at a time, leaving most cards available for exact search reuse. The turnover stream presents alternative drafts for the whole day. With frequent rewrites or a small cache, hashing cards, retaining captures, comparing fields and maintaining the graph can cost more than the short calculation. A delay can also reach every remaining scene when there is no slack.
