# Foam retained in equipment cases

A case maker estimates the volume of foam in finished inserts and spare sets. A production batch gives the model, case count and number of spare sets. Every batch of a model uses its complete layer list. Two identical entries in that list mean two physical layers.

Each layer specifies a stock board, a cutting jig and a thickness. The board supplies raw dimensions and an equal trim allowance on every edge. A jig specifies a row of identical rectangular pockets. A zero-pocket jig leaves a solid pad.

Subtract the pocket area from the trimmed rectangle and multiply by layer thickness and set count. Dimensions are millimetres and the sum is cubic millimetres. Pockets pass through their entire layer without overlap. The estimate excludes offcuts, adhesive and compression during use.
