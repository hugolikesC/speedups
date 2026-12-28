# Restoring a cricket scoreboard

A display reconnects with a saved state and an ordered journal of scoring
events. Recover its over counter and free-hit indicator at the end of each
independent journal. Other displays handle runs and wickets.

## Display rules

An innings allows 20 overs of six counted balls each. The state is twice
the counted balls plus one if a free hit is pending. For example, state 11
means five balls and a pending free hit. State 240 means 20 completed overs.
The display then stays there until a new innings starts.

| Event code | Effect before the limit |
|---|---|
| 0 through 6 | A counted delivery with this many runs advances the counter and clears the flag. |
| 7 | A wide leaves both fields unchanged. |
| 8 | A no-ball sets the flag without advancing the counter. |
| 9 | A new innings clears both fields from any state. |

Starting from 11, the events 7, 4, 8, 7 leave state 13. One ball counted,
completing the over. The no-ball set the flag and the last wide preserved it.

## Traffic and manual implementation

Each seed generates 32 journal windows of 1,200 to 2,600 events. Windows
can begin and end mid-innings. The synthetic scoring mix assigns 95 percent
of draws to counted balls, 3.6 percent to wides and the rest to no-balls.
After each restart, an innings normally lasts 120 counted deliveries.
One quarter are assigned an earlier finish between 60 and 119. The next
start is recorded explicitly. These are simulation choices, independent
of any particular tournament.

The manual solution searches backwards for the last start. Without one it
keeps the supplied initial state. It removes wides from the remaining
events, counts all deliveries except no-balls and caps the result at 120
balls. The final non-wide delivery determines the flag unless the cap was
reached. If no such delivery exists, both starting fields survive.

The method uses the fixed display rules. Additional corrections or different
transition tables would need a new derivation. Work and temporary space
are linear in the length after the last start, which can be the entire
journal. No index survives a call.

Run `python3 -B check.py` for both seeds, every single transition, empty
inputs, ordered combinations and long histories checked against full replay.
