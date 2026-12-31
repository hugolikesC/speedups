# Battery inventory and device compatibility

A stock movement records a signed unit change, pack type, depot and lot. Each complete choice adds a compatible device family, a model in that family, a service kit for the pack and a pickup slot at the depot. Counts include repeated movements and inactive options. Each inactive option has weight zero. The weighted total by depot tracks the net change in active choices across units.

The seed varies catalog sizes and demand. At most one movement in twelve involves a retired pack with no current match. Popular packs receive extra demand. Families can accept multiple packs.

A movement can match five families with four models each, three kits and five slots, giving at most 300 combinations. With two or more stock movements, each depot has at least two slots. The model assumes independent options and ignores booking conflicts, kit shortages and model-specific exceptions within a family.
