# Forecasting drift on water meter rounds

The solver assumes one repeating circuit per district and up to two verification streets of at most 20 meters each. The last district can absorb 39 meters beyond the usual maximum of 240.

Short forecasts follow the route directly. Longer forecasts index unseen meters until a repeat or a known stop, sometimes beyond the forecast horizon. The index stores circuit order, drift before each stop and drift per lap.

Suppose a street joins at position j after d departures. Walk directly for shorter visits. Otherwise add j and subtract d from the visit count. Divide by circuit length for the lap count and final position. Correct the lap total by adding street drift and final prefix drift, then subtracting entry prefix drift.

Work and storage are linear in meters and requests. Large totals use arbitrary precision.
