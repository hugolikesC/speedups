# Waiting for a weekly rail connection

Each string describes one possible transfer at a station. The output is the number of minutes from arrival until the first departure that allows enough time to change trains. A departure exactly at the end of the transfer window counts.

In `5 2350 25 0015 0000010`, the incoming train arrives on Friday at 23:50. The passenger needs 25 minutes to change trains. The connecting train leaves at 00:15 on Saturday only. The answer is 25. Increasing the minimum to 26 misses that train and makes the answer 10,105 minutes.

The five fields are the arrival weekday from 1 for Monday through 7 for Sunday, a four-digit arrival clock, minimum transfer minutes from 0 through 120, a four-digit departure clock and seven operating flags in Monday to Sunday order. Clocks use HHMM on a 24-hour day. At least one flag is 1. The schedule repeats weekly at the same station with no exceptions or clock changes.

## Two ways to find the departure

The single conversion measures the time from the end of the transfer window to each active weekday's departure, wrapping around the week. It adds the minimum transfer time to the shortest such interval.

The batch calculation subtracts 40 per hour from a numeric HHMM clock to convert it to minutes. Let gap be the difference between the departure and arrival clocks on the same date. Each later date adds 1440 minutes. Rounding the required additional minutes up to whole days gives the earliest possible departure date. That date can be two days ahead when an overnight connection is too tight. If the service is inactive then, a search in two copies of the seven flags finds the next operating day across the week boundary.

A fresh ordered dictionary holds one result per distinct string. When all strings are distinct, dictionary values already follow input order. Repeated inputs use a lookup per position or one repeated result for a uniform batch. Hashing and storing distinct strings can cost more than direct conversion for small batches or simple schedules. The batch discards the dictionary when it returns.

## Input coverage

Successive arrival times advance by 277 minutes modulo 10080. Those numbers are coprime, so all 8192 requested rows can have distinct weekly arrival times. The seed varies the starting time, departure offset, minimum transfer and service pattern. Checks use two seeds and an independent day-by-day search, including exact cutoffs and a missed weekly departure.
