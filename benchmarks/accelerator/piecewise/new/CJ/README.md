# Metering a workshop load test

A workshop forecasts the electricity charge for a staged load test. The meter starts at zero. Each equal interval consumes a whole number of watt-hours, increasing by a fixed even increment as the load rises. Prices are synthetic microcredits per watt-hour. The result is the total charge in microcredits.

The middle of the run carries a higher price. The first and last busy intervals are the two roots of a quadratic, with both endpoints included. A separate volume discount applies only to energy consumed above a cumulative quota. Opening and closing readings are quadratic in the interval index. An interval that crosses the quota earns a discount on just its excess. Closing exactly at the quota earns none.

The direct loop maintains the meter reading and the next consumption increment. The model assumes uninterrupted operation, fixed rates and no meter resets. Long horizons exercise arithmetic beyond practical test durations.
