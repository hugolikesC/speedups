# Highlight four notices in a five-a-side league bulletin

The match desk publishes a complete text bulletin on every poll. A board with four slots needs the most relevant notices and their locations so an editor can jump to them. Each reply contains four triples of start, exclusive end and exact notice text in display order. Offsets count characters from zero in the current bulletin.

A notice such as `Fixture 47 @ 11:20 Court 3 [LIVE 2-1]` starts at a word boundary. The fixture number uses decimal digits, the kickoff uses a 24-hour clock and the court number is positive with no leading zero. Status is `NEXT` or `MOVED` for a scheduled game and `LIVE` or `FINAL` with two one- or two-digit scores for a game under way or completed. Each bulletin must have at least four matches, all on the same day.

The board uses this order, breaking ties by first appearance.

1. Court changes, earliest kickoff first
2. Live games tied or one goal apart, ties first
3. Upcoming games, earliest kickoff first
4. Other live games, smallest margin first
5. Finals, latest kickoff first

The direct path uses regular expression matches and a stable descending sort. The integrated path searches one revision at a time. It maps the captures to a status and either the live goal margin or the kickoff minute. A second stage assigns a priority using a band of 1,440 points for each category. A minute or goal margin always fits within one band. The top four positions select spans and text from the current hits. A court or fixture number can change without affecting the ranking.

The local stream follows one round through goals, court moves and final whistles. Exact repeats can reuse search results. A changed bulletin still needs a scan, but unchanged captures can share calculations across polls. Even different scorelines can yield the same margin. The turnover stream switches match days on every poll. Materializing every capture, checking keys and maintaining the ranking can cost more than sorting a short list with cheap scoring rules.
