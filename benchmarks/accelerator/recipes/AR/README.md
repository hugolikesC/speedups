# Highlight platforms on model railway running cards

A club edits the timetable for a model railway exhibition. Each preview lists a card per requested train in order, including any duplicates. The printed card shows the destination, timed stops and an optional operating note. The editor also needs the character ranges to highlight. A note such as “Change from Platform 1 to Platform 2A.” adds two highlights beyond the scheduled stops.

## Input and output

Each session starts with field pairs followed by frames of replacements and train codes. Apply all replacements before reading any codes, even when the request is empty. Each run specifies a line, direction, departure in seconds and optional note. A line selector chooses a path with at least two stations and one travel time per adjacent pair. All selected stations need a label and a platform for the requested direction. The reverse service reverses both stops and travel times.

Add dwell time at intermediate stops. Print departures and the final arrival rounded to the nearest minute, with half minutes rounded up and times wrapping at midnight. Accumulate in seconds throughout. The editor assumes complete data and leaves track conflicts to the planner.

Each frame returns a tuple of `(card_text, highlights)` pairs. Each highlight contains a half-open character span for the whole match, the number as text and the bay letter or `None`. The case-sensitive pattern matches the word `Platform`, one space, a number from 1 to 99 without leading zeros and an optional A or B, ending at a word boundary.

## Reuse across previews

The direct version rebuilds each card and scans it with a compiled regular expression. The integrated version watches the run, selector and fields needed on the selected route. Editing travel time on the other route can leave a card valid. Switching the selector makes the new route and its latest edits visible. Two subsequent stages compute the displayed timetable and format the text. A small change in seconds can produce an equal timetable. Search receives the finished strings and can reuse matches for unchanged cards, including their notes.

Both streams request 24 trains in each of 24 previews. Local edits typically change one field. Turnover tries alternative day plans with new start times, spacing, notes and route assignments. The first preview has no saved work. Tracking dependencies, comparing tuples and retaining matches can cost more than rebuilding short cards, especially when most trains change or the cache holds only a few cards. Both paths assemble every reply.
