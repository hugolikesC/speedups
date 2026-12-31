# Onboard time for every contiguous train journey

A local train serves a line with n legs between adjacent stations. The timetable planner wants the sum of travel times in seconds across every possible forward journey. Dividing this total by the number of station pairs gives the mean for equally weighted trips.

The outer index picks the last leg ridden. The inner index picks any first leg up to and including that leg. Each passenger waits on board at intermediate stations only.

The model represents increasing station spacing toward the suburbs. Running time grows by an even number of seconds per leg, so the mean of the first and last running times is an integer. Multiplying this mean by the leg count gives the ride time before adding station stops.

The model excludes platform waits, express services, passenger demand and delays.
