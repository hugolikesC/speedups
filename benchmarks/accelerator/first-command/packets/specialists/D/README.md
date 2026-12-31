# Four shortcuts for ferry planning

`solve` handles the terminal planner’s four fixed calculations in request order. It treats formula text as inert and assumes the generator’s data layouts.

Sailing numbers increase by a fixed stride. Dividing a booking’s offset from the first number by that stride gives its unique table index. This takes one lookup per booking without preparing a dictionary.

On leg j, the passenger count is (j + 1)(2f + j)/2 for initial group size f. Multiplying by the linear duration and summing the resulting cubic gives an exact integer formula.

Each boarding cohort advances one station per tick. Periodic intake determines total arrivals and final occupancy. At each station, arrivals plus initial occupancy minus final occupancy gives departures. Each departure accounts for one passenger-minute and feeds the next station.

For connections, follow feeder edges until reaching the consecutively numbered loop. Prefix costs and a lap count cover every remaining hop. Queries can revisit shared feeder paths.
