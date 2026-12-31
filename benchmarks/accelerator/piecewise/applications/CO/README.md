# Seasonal wear reserve for an amusement ride

A park budgets for replacement parts by setting aside a few cents per ride cycle. The result is the total reserve in cents over a season of `n` days. A seed selects the daily cycle counts, wear rates, demand thresholds and opening credit.

On day `x`, forecast demand is `4*x*(s-x)/s²` with `s = max(1, n-1)`. Demand rises toward midseason and falls again. The timetable switches from quiet to regular at its first threshold and to peak strictly above its highest threshold. Heavier passenger loads raise the reserve per cycle strictly above an intermediate threshold. A supplier credit reduces the rate for an initial fraction of the season, rounded up to whole days.

Integer comparisons preserve exact ties. An empty season costs zero. Short seasons may skip tiers. The model assumes a fixed forecast and ignores downtime, accumulated damage and actual repair dates.
