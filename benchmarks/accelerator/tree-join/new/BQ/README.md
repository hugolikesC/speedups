# Watering calendars for planted beds

Districts review up to four weeks of planned watering. Each zone belongs to one controller and contains one to eight planting blocks. Controllers share run profiles and can select different profiles on weekends.

A match pairs a zone and planting block with a weekday on its controller, a pulse in that day's profile and a calendar date falling on that weekday. Counts by district include scheduled pulses during rain holds and zone outages. Those matches contribute zero to the weighted total. Otherwise each pulse contributes its duration in ten-minute units multiplied by the number of beds in the block.

Each planting block has at most five scheduled weekdays, three pulses per profile and four dates per weekday. This bounds its contribution to the count at 60. Rain can persist across dates but affects every district equally. The model omits flow limits and local weather differences.
