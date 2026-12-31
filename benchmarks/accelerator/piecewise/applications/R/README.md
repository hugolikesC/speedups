# Printer maintenance reserve

A print shop sets aside cash during a growing production run. On day zero it prints 20 to 50 bundles of 100 impressions. Daily output increases by one bundle. The seed selects the starting volume, contract thresholds, rates in cents per bundle and closing invoice.

The opening meter on day x equals x times the starting volume plus x(x−1)/2 bundles. Two quadratic comparisons use twice that reading. The warranty rate ends at 20 to 30 percent of forecast volume. Heavy use pricing starts at 62 to 74 percent. Both thresholds round down to whole bundles. Crossing a threshold during printing affects the next day’s rate.

The result is net reserve change in cents. A final cleaning invoice can make it negative. An empty run incurs no invoice. The direct loop updates the meter after each deposit. The model assumes uninterrupted growth and fixed terms. Very long horizons test arithmetic beyond practical print schedules.
