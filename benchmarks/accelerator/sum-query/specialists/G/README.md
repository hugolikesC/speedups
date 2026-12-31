# Summing bike, rack and collection quotes

The fixed query pairs every row of trips, bikes, racks and vans without filters. Each charge depends on the trip and one supplier. The first field of each supplier row is an unused offer code. Duplicate rows still count separately.

One pass over trips totals riders, requested racks, rider-days, rack-days and road kilometres. Compute each day product within its own row to preserve correlations. Subtracting riders from rider-days gives the number of additional bike days after the first.

Sum each supplier price column. Multiply bike booking fees and van callouts by the trip count. Apply first-day and subsequent rates to their respective rider totals. Fitting and removal use rack counts, daily rack prices use rack-days, and van mileage and loading use kilometres and riders.

Each supplier subtotal repeats for every choice from the other two catalogs. This includes rack offers even when their contribution cancels. An empty table makes the answer zero. The solver uses exact integer arithmetic, linear work in total rows and constant auxiliary storage.
