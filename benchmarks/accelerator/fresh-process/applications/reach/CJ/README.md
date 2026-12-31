# Tracking component changes through assemblies

Each edge points from an assembly to a component. An audit asks whether changing the target affects the source, including when both name the same item.

About a tenth of the catalogue is shared stock. Each product line starts with local parts. Assemblies use two to five slots for earlier items, allowing repeated parts. A line can have one stale reference that creates a short cycle. Shuffled IDs hide design order.

Each pass visits assemblies in random order. Each request has a two-fifths chance of tracing up to six links and the same chance of sampling its own line. Others sample the whole catalogue. The model excludes shared subassemblies across lines.
