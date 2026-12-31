# Mug washing between café service rounds

A café shares one washer between regular and tall mugs. Each fifteen-minute interval starts by shelving the previous basket. Staff serve a scheduled number of drinks and collect those mugs by closing time for the interval. The washer then takes all dirty mugs of one size or stays idle.

The first six fields count clean, dirty and drying mugs, with regular before tall in each pair. The seventh adds fifteen mug-minutes per mug already waiting at the start. The eighth tracks milliliters of water, including a fixed fill and a rinse allowance for each mug washed.

Every size gets a wash within three intervals. Loads therefore fit baskets holding 24 regular or 15 tall mugs. Each size retains its total stock. Both queues reset every roster, so cumulative costs grow at most linearly. The model assumes timely returns, fixed demand and no breakage.
