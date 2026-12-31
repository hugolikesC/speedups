# Counting service choices by depot

BQ has two links with the same layout. A compatibility row carries a family and a pack. A stock movement carries a pack and a depot. In both cases, the first key selects a summary and the second selects an accumulator.

Count models and sum their weights by family. Each compatibility row adds its family count and its own weight times the family total to its pack. Every compatible model choice can pair with every kit for that pack, so multiply their counts and weighted sums separately. Repeat the operation with stock movements and pickup slots. Only positive match counts determine which depots appear. Zero weights and cancellation preserve those counts.

The solver assumes BQ’s fixed columns and edges. Dictionaries accommodate arbitrary signed keys but consume space per distinct key. Sorting applies only to surviving depots.
