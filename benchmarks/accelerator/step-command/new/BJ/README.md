# Replaying a target-throwing scoreboard

A scoreboard demonstration replays five recorded heats between two teams. One tick updates three point balances, the red score, the blue score and the bonus available for the next contest. Each hit earns one point. The team with more hits in that heat also takes the available bonus. A tie carries the bonus forward. After scoring, the board adds the next stake, which doubles for the fifth heat.

The last and first heats tie, so the bonus crosses the replay boundary. Recorded hits alone decide the winner. The running scores never affect the outcome.

Each existing point goes to exactly one balance. Every linear column therefore has one unit entry, a property preserved by composition. At most 26 fresh points enter each tick, so offsets and totals grow at most linearly. Even at 10¹⁵ ticks the generated totals fit within 55 bits. The model excludes score corrections and changing results.
