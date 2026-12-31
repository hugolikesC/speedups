# Allocating ingredient packets to baking batches

A bakery records production runs by oven line. Consecutive postings often share a recipe and tray size. Staple recipes occur more often. Drafts have zero weight and a reversal negates the preceding run count.

Each posting joins one tray format by capacity and up to six blend requirements by recipe. A blend specifies up to five ingredient kits. Each kit draws packets from one to three stock lots. The lot record gives packet mass in units of 25 grams. Multiplying signed runs, tray scale, blend portions, kits, packet count and packet mass gives the contribution to net planned mass by oven line. Counts include every matching allocation path, even for drafts.

Catalogs grow roughly with the square root of the posting count. Each posting has between one and 90 paths. Allocations stay fixed throughout the ledger. The model ignores shortages, substitutions and waste.
