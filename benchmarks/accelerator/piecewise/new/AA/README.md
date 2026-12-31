# Extra traction power for a railway service

A railway reserves one megawatt of traction power. Each minute the supplier charges for every additional megawatt or fraction thereof. The result is the total surcharge in cents. A discount applies before a tariff change near the middle of the service window. A premium applies afterward.

The forecast rises and falls as trains enter and leave service. At minute x, multiply x by the remaining minutes and by a scale of ten or twelve, then divide by the squared span between the first and last samples. Peak demand cannot exceed three megawatts. Strict comparisons against one and two megawatts preserve the lower charge at an exact threshold. Empty and single-minute windows incur no surcharge.

This synthetic forecast omits individual train movements, regeneration and demand averaging. Very long windows test integer arithmetic. Run `python3 -IBS -bb check.py` for short totals and sampled boundary costs.
