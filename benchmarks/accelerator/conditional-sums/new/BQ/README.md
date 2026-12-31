# Street lighting across one day

A lighting planner compares the daily electricity demand of two lamp groups on one control cabinet. Slot x starts x equal time steps after midnight. The result sums watts over slots. For a nonempty day, multiplying by 24 and dividing by the number of slots gives watt-hours.

A synthetic daylight curve peaks at noon. Its value at each slot midpoint determines the setting. At or below the darkness threshold, crossing lamps run at full power. Ordinary street lamps also run at full power except during quiet hours spanning midnight. Only complete slots within those hours receive the reduction.

Between the thresholds both groups use twilight power. At the upper threshold the lamps switch off. The cabinet draws standby power throughout.

The model omits weather and switching delays. The check counts symmetric morning and evening slots by integer square roots.
