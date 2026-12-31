# Lighting cues by shooting day

`generate(seed, n)` schedules 1 to 8,192 film scenes. Each day stays on one stage, and successive scenes often reuse a lighting plan. Each plan lists cue sheets in playback order. Several plans can share a closing fade. A cue addresses a control channel. The patch lists its fixtures, and the inventory lists each fixture’s lamps.

Group by shooting day. Each match counts one lamp addressed by one cue in a scene, including holds. The weighted total adds signed dimmer steps multiplied by lamp rating and planned passes. Opposing changes can cancel. This score ignores timing and brightness limits and cannot estimate energy use.

One scene reaches at most three pages, ten cues per page, four fixtures per channel and three lamps per fixture. That bounds the count at 360 per scene. Small inputs limit alternatives to keep each table within the row budget.

Run `python3 -IBS -bb check.py` to verify counts without expanding the joins.
