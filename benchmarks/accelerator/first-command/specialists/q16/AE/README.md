# Shared paths for irrigation forecasts

Each tank and valve state determines its successor and the litres delivered before moving. For up to eight slots the solver follows those transitions directly. Longer forecasts trace each unseen state once until reaching a cycle or an earlier path. Sparse requests use a dictionary, while larger batches can use a state-indexed list.

Suppose a path delivers V litres in d steps before reaching cycle position i. Let P count litres before each cycle position. Store the offset i − d and credit V − P(i). Adding the offset to a forecast length of at least d gives the cycle turns and final position by division. The credit, whole turns and final prefix give total litres.

Earlier endpoints use differences of credits along shared path segments. This may cross several segments, bounded by 12 valves times 96 tank levels per station. All storage is local to one call.
