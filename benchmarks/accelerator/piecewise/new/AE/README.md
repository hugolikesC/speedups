# Day-pass revenue for a parking garage

A new garage sells one day pass per occupied bay. The forecast starts below capacity and adds a fixed number of customers each day until all bays sell out. Each index is a day starting at zero. The output is total revenue in cents.

An event raises the daily rate between two advertised dates. The product of the differences between today and each date is nonpositive exactly inside that interval, including both endpoints. A launch discount reduces either price during the first few weeks. The literal loop recovers the dates once with an integer square root and tracks daily sales up to capacity.

The forecast assumes no turnover within a day and no demand response to prices. Long windows test exact arithmetic. Run `python3 -IBS -bb check.py` to compare short forecasts and sample both sides of every change in large windows.
