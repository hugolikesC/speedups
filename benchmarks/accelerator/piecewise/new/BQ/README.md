# Monthly ticket margin for a venue contract

A promoter forecasts ticket sales over a contract lasting n months. Sales volume and ticket price each rise by a fixed amount per month. The total is ticket revenue less venue rent, booking fees and extra entry staffing, measured in cents.

The venue receives the greater of a monthly guarantee and ten percent of gross sales. Prices are quoted in whole dimes, so multiplying the dime price by tickets sold gives the revenue share in exact cents. Both factors grow with the month index, making the rent threshold quadratic.

The booking service offers an introductory fee for a fraction of the contract, rounded up to whole months. An additional staffed desk costs a fixed sum only when sales exceed its threshold.

The projection ignores refunds, capacity limits and other production expenses. Very long contracts test integer arithmetic beyond realistic forecasting horizons.
