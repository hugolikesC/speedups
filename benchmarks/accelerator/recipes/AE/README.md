# Theatre rehearsal calls and scene changes

A stage manager receives a fresh copy of the rehearsal sheet after every revision. For each copy, return a tuple of (title, acting start, release) rows in running order. Times are integer seconds from midnight. A skipped scene has no acting start and releases the stage immediately. The next scene can begin its changeover at that release.

The setup contains the ordered scene titles. Each snapshot is ASCII with LF after every line, including the last. The first line gives the call time, for example `Call 36000`. A cue such as `03 D 0045 Turn the backdrop` has a two-digit scene number starting at 01, a letter, a four-digit quantity and a note, separated by single spaces. Notes have no scheduling effect. The example expects valid sheets for a fixed running order of one to twelve scenes.

* Each scene has one T row for the number of takes and one F row selecting tape marks (0) or full scenery (1).
* All other rows give seconds. Add rows of each kind within a scene. Missing kinds contribute zero. For tape marks, allow M seconds before acting. For full scenery, the deck crew (D) and props crew (P) work in parallel, so allow the larger total.
* Allow A seconds of acting per take and R seconds of reset between takes. Zero takes skip the entire changeover.

The ordinary implementation splits the complete sheet into lines, sums the fields and walks the scenes once. The integrated implementation gives `documents` the same complete snapshots. Each fragment retains its first and last partial lines and sums only rows enclosed by two line breaks. Joining two fragments containing line breaks closes exactly one row between them. A fragment without a line break simply extends a boundary. This also preserves the header at the front of the complete sheet, even if a cut falls inside the call time.

The first sheet initializes `queries` with the call time and seven fields per scene. Each later sheet supplies only fields whose values changed. Even an unused edit must be committed. For example, the props crew can revise its estimate during a tape rehearsal, then the manager can switch to full scenery. The new start must use the revised estimate. Start and release questions read only the selected tasks and ask earlier questions for the times they need. The twelve-scene limit keeps every path within 24 questions.

Local revisions change individual cues or notes, allowing unchanged document fragments and unaffected answers to be reused. Turnover replaces the plan for each rehearsal. An early change can affect every later scene. Finding common blocks, merging totals, comparing every field and tracking dependencies can cost more than a fresh calculation on these small sheets.
