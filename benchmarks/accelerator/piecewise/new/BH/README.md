# Job credits for compatibility testing

A software team adds one supported file format version to each successive test run. The lab installs every version once and tests conversions between distinct versions in both directions. With v versions there are v installs and v(v − 1) conversion jobs.

The lab charges separate credits for each installation. A fixed allowance covers conversion jobs on every run. Only jobs above that allowance incur an additional charge. The team books discounted runners for a contiguous part of the campaign. The first reserved run gets the discount and the first run after the booking pays the ordinary rate.

The first run also earns a welcome grant. A short campaign may earn more credits than it spends. An empty campaign receives nothing.

The loop prices each run using integer credits. It assumes every conversion is supported and ignores retries and unused capacity. Very long campaigns test arithmetic beyond practical version counts.
