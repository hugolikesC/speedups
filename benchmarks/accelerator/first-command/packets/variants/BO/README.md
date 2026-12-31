# Shelving estimates without a routing table

Each schedule starts with a compulsory advance. After one such advance per station, all kits present at the start have reached stock. Earlier full periods therefore contribute only their net change in inventory. The solver applies that change to stock and replays at most sixteen shifts in place, moving downstream stations first.

The first trolley query gives the circuit length. Whole laps plus a signed slice sum avoid building a prefix table or importing a helper. Repeated slices can cost more on longer circuits. These formulas assume the workshop layout.
