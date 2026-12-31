# Projecting display case lighting cues

A museum schedules spotlights along both sides of an aisle. Each cue illuminates one case for a recorded number of seconds. The operator needs the next case and the cumulative difference from a budget of 30 seconds per cue. Positive totals mean the sequence is late.

Each gallery has its own circuit. Case numbers alternate across the aisle. The public sequence follows one side outward and the other back, skipping short sections reserved for previews. Starting inside a preview plays its remaining cases before rejoining the public circuit. The entrance has a longer introduction.

Trials start from bookmarked entrances and previews or resume at arbitrary cases. A fixed integer sequence selects galleries, durations and starts before cue counts are drawn. The model excludes interruptions and changes of schedule. Direct replay is for short runs. Large counts test generation without playing the cues.
