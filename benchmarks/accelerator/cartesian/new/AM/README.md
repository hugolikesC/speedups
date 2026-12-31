# Pallet height variation at a wrapping station

A parcel depot checks how closely loaded pallets meet the wrapper's height preset. Each carton lot records free and compressed heights, separator thickness in millimetres and planned pallet count. Each station trial records the tier count, measured deck and cap heights and a preset based on nominal dimensions.

Pair every lot with every trial. The top tier keeps its free height. All lower tiers settle equally, with one separator between adjacent tiers. Square each height error before weighting by planned loads so opposite deviations cannot cancel.

Divide the sum by the trial count times total planned loads for mean squared error in square millimetres. The model assumes compatible footprints and ignores uneven settling and changing compression with depth.
