# Project the qualifying places in a five-a-side league

A league organizer is planning a day of catch-up games. Which 16 of 128 teams would qualify if the current bookings and score predictions held? Only 32 teams have games that day. A team with a finished season can still move above the cutoff if a rival loses a fixture.

## League rules and inputs

Each win earns three points, a draw earns one per team and a loss earns zero. Each frame returns the leading teams as ordered pairs of team ID and total points. Higher totals lead and smaller registration IDs break ties, including at the last qualifying place.

The setup gives the team count, number of places, completed results, last playable slot per venue, group bookings, fixture list and predicted scores. IDs are zero-based positions. Each group books two pitches for consecutive slots. A fixture specifies the group, slot offset of zero or one and the two teams. The fixture counts when its start plus offset stays within the venue's inclusive limit and both goals are known. A score pair contains two nonnegative integers or two missing values. An excluded prediction remains available if the booking changes.

Each frame replaces selected venue limits, bookings and scores together. A booking gives a venue and start slot. The initial frame reads the starting projection. The local stream revises a few scores and occasionally swaps venues or adjusts a slot. The turnover stream compares whole alternative schedules and forecasts.

## How the two operations connect

Both paths tally ten completed rounds once from individual results. Ordinary Python copies these standings, adds the eligible games and stably sorts team IDs each frame.

The integrated path builds an explicit dependency graph with `graph()`. Each booking produces the number of playable rounds, shared across its fixtures. Each side of a game contributes to one team total. Changing a prediction from 2–0 to 3–0 leaves both point awards unchanged, so the graph can stop propagation there.

The ranking from `rank(initial, k)` starts with all completed standings. Each frame compares the 32 graph outputs with current points and sends only changed absolute totals. This includes decreases and withdrawals. The ranking retains all 128 teams, including those outside the graph.

A venue switch can select any closing limit, so every booking node depends on every limit. Broad edits can reach most of the graph. Compilation, reading all targets, finding changed scores and maintaining the ranking can outweigh the small integer calculations and a fresh sort. The checks compare complete replies independently because explicit graph and ranking operations have their own update rules across accelerator modes.
