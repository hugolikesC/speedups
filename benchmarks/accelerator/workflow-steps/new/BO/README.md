# Balancing a racing board with a fixed movement deck

A designer tests how the first movement card affects a race. Each state identifies a board, a square and the next card. Turns move clockwise by the card value and advance the deck cyclically. Crossing the start awards a lap bonus. A marked bridge sends a piece farther along the track for one token. Only the final square pays its printed reward or penalty.

The catalogue contains independent tracks of different lengths. A small remaining allocation of states can form a training board with one repeating card. Scenarios compare different starting cards at the same square over the same number of turns. Each answer gives the resulting state and net tokens earned from zero.

The model excludes player decisions, shuffled decks and interactions between pieces. Very long runs exercise integer arithmetic beyond ordinary games.
