# Shipment rebates as daily volume grows

A carrier offers a merchant two rebate tiers based on completed shipments. Each morning the merchant qualifies for a rate in cents per parcel for that day. Reaching the higher tier also earns a single activation bonus. Crossing a threshold during dispatch changes the next morning’s rate. Earlier parcels keep their original rates.

Daily shipments start at a positive count and increase by two or four. Summing these counts through yesterday gives a quadratic in the day index. Two tests compare that total with contract targets set as percentages of forecast shipments, rounded up. A third checks yesterday morning’s total to identify the first premium day. A short campaign can skip the lower tier entirely.

The loop tracks actual dispatch counts and clears the bonus after payment. Long horizons test integer arithmetic without physical capacity limits. Run `python3 -IBS -bb check.py` for literal comparisons and samples around both thresholds.
