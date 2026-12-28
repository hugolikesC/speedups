# Match cards for a league help board

The matchday desk has space for ten club links. Each complete revision of the help board determines which clubs get links and in what order. The official fixture feed supplies the information shown beside each link. Two clubs in the same match keep separate links and share the same card.

The setup contains a fixed roster of distinct ASCII club codes, the number of links and the draw in fixture order. Each club plays once. A fixture gives the home club, away club and opening slot as minutes after midnight and a venue. Each frame supplies the entire board as bytes plus absolute updates to numbered slots or scores. An unreported score is represented by None. Updates take effect before display.

Each reply is an ordered tuple of club code and card pairs, both in bytes. Count exact, case-sensitive mentions in maximal runs of ASCII letters, digits and underscores. Club codes cannot begin with a digit. The most frequent clubs come first, with roster order breaking ties even at zero mentions. For each selected club show the kickoff and venue until the result is reported, then the final score.

The ordinary path splits the board using a byte translation table, counts tokens, stably sorts the roster and looks up each card. The integrated path uses `words` to track the same ranking across revisions. Its IDs select the distinct club requests sent to `watch`. The lookup reads a result first and reads the slot only for an unfinished game. The `then` stage formats match details, so a request for the other side can reuse the same rendering. A venue change can alter a card even when the board stays identical.

Both streams cover a round of 16 fixtures with court swaps, a kickoff change and final results. The local board grows as questions arrive. The turnover board replaces the digest with fresh questions from another mix of matches. Local additions can leave most token counts and fixture lookups intact. Wholesale revisions can require recounting, and tracking dependencies and assembling request tuples can cost more than these simple lookups and formatting operations.
