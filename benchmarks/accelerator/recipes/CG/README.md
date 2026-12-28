# Projecting medal games from court bulletins

A local league posts a byte bulletin for each division. After every update,
publish the projected gold and bronze games in division order. Each notice
gives the stage, both teams, court and earliest start. Semifinal A supplies
the first team and B supplies the second. The winners play for gold and
the losers play for bronze. A level score leaves both places from that
semifinal marked TBD.

Each snapshot contains the same divisions in the same order. A bulletin
has four GAME lines ordered A, B, GOLD and BRONZE. Each gives an East or
West court code and a same-day start in hours and minutes. The first two
also have team codes and a provisional score. Other lines are ignored.
The feed supplies valid bookings on separate medal courts. Each semifinal
lasts 25 minutes. Allow 15 minutes of rest and another 10 minutes for a
change of venue. Start each medal game at the latest of its booking and
the two teams' ready times. This projects starts within a division and
assumes courts remain available for delays.

The direct version scans each bulletin with a compiled bytes pattern and
calculates both notices afresh. The integrated version sends the snapshots
through search. Captured fields initialize a graph on the first snapshot.
Later, changed match rows supply replacements together in one graph update.
Each semifinal score margin feeds both team selections. Each medal game's
court and both semifinal schedules determine the ready times, which feed
the start calculation and then the notice. Increasing a lead can leave the
team selections unchanged. A court swap can change both transfer times
without changing the scores.

The local stream edits one to three of sixteen divisions per snapshot.
Search can reuse unchanged bulletins and the graph can skip unaffected
calculations. The turnover stream supplies a fresh draw each match day.
Graph setup, storing captures, comparing rows and applying widespread
edits can cost more than recalculating these short notices directly.
