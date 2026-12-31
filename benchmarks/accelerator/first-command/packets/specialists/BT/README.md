# Planning grocery packaging in one batch

The four reports use fixed formulas. Consecutive, unique stock codes give a direct index into the band sizes. Short orders calculate lengths on demand. Longer lists tabulate each length once.

In the tray prototypes, each possible side appears once with every different partner and twice in its square. The mean sum of the two sides is therefore n plus one cells. Multiplying by the number of prototypes and copies gives total paper length in millimetres after allowing for seams.

The line shifts one to three buffers simultaneously. Counting each feed phase gives remaining stock. The latest feeds and any surviving initial contents fill the buffers. Conservation gives completed packs.

Cutter states advance consecutively until a return edge. Prefix sums measure the leader and partial travel. Each wrap adds one cycle length. This requires contiguous cutter logs with a single repeating section per cutter.
