# Fan assembly totals by line

The BY schema joins both housings and motors to a ticket’s model. Each stock index stores a lot count and a sum of weights per key. The first pass over housings combines each with its matching gaskets and accumulates both quantities by model.

For each motor with compatible leads, multiply its count and weighted sum by the corresponding housing totals. Add these products directly to the same model record. This works because every housing choice can accompany every motor choice for that model. Tickets then supply the line, signed quantity and coating key. A positive count keeps a group even when its total cancels.

Each table is read once. Dictionary space depends on distinct keys, and the output requires sorting line labels. The implementation fixes only the BY tree and grouping column. It requires no particular key range, order or lot multiplicity.
