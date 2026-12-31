# Reserving board time for a growing chess club

A training club starts with two players and adds one each week. Everyone plays everyone else once at each session. The organiser wants the total board-seconds to reserve across all sessions, including time to reset a board after each game.

The outer loop counts weeks from zero. The next picks a player by that week's rank, with zero strongest. The last visits only stronger opponents. This counts each pair exactly once, even though the membership grows.

Each player receives the same basic clock allowance, which increases weekly as training progresses. The weaker player gets extra seconds for each rank separating the pair. The seed selects the starting allowance, weekly increase, handicap and reset time.

The estimate assumes full attendance and no time added per move. Simultaneous games occupy separate boards, so elapsed session time can be shorter.
