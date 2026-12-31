# Packing hardware kits in batches

A factory uses a standard shipping carton for four sizes of hardware kit. One tick advances the line by one batch. The filler cycles through products packed six, twelve, eight and four kits per carton. The plan also specifies how many empty cartons to stage for the next batch.

Five counters record staged empties, filled cartons awaiting sealing, kits in those cartons, total sealed cartons and total sealed kits. Initially the sealer holds four kits per carton and the ledger includes an earlier eight-kit run.

Each tick the sealer adds its waiting load to the ledger. Simultaneously the filler packs all staged cartons using the current product count. This batch waits until the next tick for sealing.

Each batch contains at most 43 cartons and 516 kits. Each load reaches the ledger once, so cumulative totals grow at most linearly. The model assumes synchronized stations, sufficient supplies and no rejected cartons.
