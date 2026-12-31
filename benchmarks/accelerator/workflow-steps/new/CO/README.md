# Following an hourly interchange timetable

Each state identifies a scheduled departure on one leg of a journey. A passenger rides to the next interchange, walks between platforms and takes the first designated onward service they can catch. A departure exactly at the end of the walk counts. Missing the final departure of the hour means waiting for the next hour.

Each request gives a starting departure and a number of transfers. The answer identifies the resulting departure and reports elapsed seconds minus a target of 30 minutes per transfer. Negative values mean time saved.

Independent circuits have different service frequencies and feeder routes. Several arrivals can connect to the same departure. Some requests check the first departure of an hour. The synthetic schedules repeat unchanged, with fixed ride and walking times. They exclude delays, capacity limits and overnight closures. Long forecasts test recurrence in this idealized timetable.
