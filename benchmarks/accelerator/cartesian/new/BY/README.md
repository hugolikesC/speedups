# Comparing weekday and weekend bus waits

A planner compares one weekday rider with one independently chosen weekend rider. Each row gives two consecutive departure times in minutes after midnight, arrivals per minute and represented service days. Busy periods have shorter scheduled gaps and higher demand. A missed trip extends the gap.

Arrivals at departure board immediately. For a gap of h minutes, equal numbers wait zero through h minus one minutes. The formula sums six times the squared wait difference across all weekday and weekend rider pairs. Divide by six times the product of the two rider counts to obtain the mean squared difference in square minutes.

This measure includes both within-group dispersion and differences in average waits. The model excludes timed arrivals and full buses.
