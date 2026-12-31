# Sales index exposure across two channels

A retailer compares campaigns lasting one through n days. Each channel can show one promotion per day, so a campaign of d days permits zero through d store exposures and independently zero through d web exposures. Each count pair gets one scenario regardless of timing.

The first exposure earns a base number of sales index points plus a signed trend for each day beyond the first. Each prior exposure reduces the next contribution by a fatigue penalty. The sum measures points across scenarios. Negative contributions are allowed. The linear model ignores channel differences and saturation.

For length d, summing exposure counts across scenarios gives d(d+1)² contacts. Total prior exposures count unordered pairs of contacts within each scenario. Counting pairs within each channel and across channels gives d(d+1)²(7d−4)/12. Summing these polynomials and the duration-weighted contacts needs a fixed number of exact integer operations. The checker independently extrapolates six tiny literal sums by finite differences.
