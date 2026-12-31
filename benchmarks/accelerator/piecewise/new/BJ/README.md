# Maintenance charges for a floor scrubber hire

A contractor hires a floor scrubber for n shifts across two sites. The first site gets the extra shift when n is odd. The workshop charges a local inspection rate there and a higher mobile rate at the second site. Transfer already includes the first mobile inspection, so a credit removes that charge exactly once. A hire of zero or one shift never transfers.

Each shift also incurs a brush maintenance reserve in cents. The tariff adds a fixed amount to a multiple of the squared number of shifts already worked since refurbishment. A supplier ceiling limits this charge. The seed sets the opening age, tariff and labour rates.

The direct loop uses an integer square root to locate the last uncapped shift. The model assumes equal shift lengths and no midhire refurbishment. Very long hires test exact arithmetic beyond practical equipment lifetimes.
