# Home freezer temperature history

A home automation hub records freezer air temperature every minute in tenths of a degree Celsius. A dashboard uses interval minima, maxima and sums to display extremes and means. The seed varies the start time, thermostat thresholds, heat gain and cooling rate. Door openings occur more often around breakfast and dinner. Each causes a brief air temperature spike and a smaller rise in cabinet temperature.

Each report has a 50% chance of looking back 15, 30, 60 or 180 minutes from a sampled reading, 30% of spanning successive compressor starts and 20% of covering a calendar day. Recording boundaries clip incomplete intervals. The model omits defrost schedules and missing readings.
