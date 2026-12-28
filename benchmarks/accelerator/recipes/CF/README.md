# Is the league bulletin ready to send?

The fixture desk receives a complete byte snapshot on each refresh. Each reply gives the publication decision and the number of missing required fields. An empty feed gives `empty`. A partial last line gives `receiving`, including any gaps already delimited. A complete bulletin with gaps gives `hold`. Otherwise the desk can `release` it.

Each ASCII row has eight fields separated by vertical bars and ends in LF. The fields are fixture ID, round and day, home club, away club, kickoff, venue, phase and score. Only kickoff, venue and score can be blank. The first two are always required. A scheduled fixture uses phase `S` and may lack a score. A final uses `F` and needs a score. The source guarantees the schema, valid nonempty values and no embedded delimiters. A snapshot may end partway through its last row.

Changing `S` to `F` can block release even though the bar and newline that follow it are unchanged. Removing a venue can bring two bars together. Three consecutive bars mark two gaps when both kickoff and venue are missing. The direct calculation uses byte counts, adding one for each triple because ordinary counting skips overlapping pairs. It also counts final markers followed by a bar and LF.

The integrated path initializes a weighted scan from the first snapshot. For every refresh, `bounds` keeps the longest common prefix and then the longest disjoint common suffix. The remaining slice goes straight into `edit`. The scan remembers a preceding bar and whether it followed an F. It counts a gap at another bar or a missing final score at LF after an F and a bar. Its terminal state tells the desk whether the last row is complete. Reusing a suffix with the right incoming state preserves matches across both splice boundaries.

The local stream follows venue moves, a result correction and a cup fixture arriving in stages. The turnover stream switches between league calendars. Small changes can leave most of the scan intact. Widely separated edits can force a large replacement. Finding the splice, copying bytes, building the table and maintaining the scan index can outweigh a few built-in byte counts.
