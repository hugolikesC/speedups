# Keeping an audio tour in step

A visitor follows the arrow at each waypoint while a recording plays one segment per leg. Each request asks where the visitor finishes and how many seconds the walk takes beyond the recording. A negative answer means the visitor arrives early.

Each district has a circuit with several possible entrances. Short approach trails feed landmarks or merge into earlier trails. Survey numbers follow no particular walking order. Popular districts receive more requests. Parties often start together, while some visitors resume at other waypoints.

Recordings assume 80 seconds per 100 metres, rounded to 15 seconds. Walking time uses a district pace, five extra seconds per metre climbed and occasional fixed crossing delays. These synthetic estimates ignore changing traffic, weather, fatigue and pauses. The model lets timing differences accumulate across repeated laps without resynchronizing. Very long requests exercise arithmetic beyond practical tour lengths.
