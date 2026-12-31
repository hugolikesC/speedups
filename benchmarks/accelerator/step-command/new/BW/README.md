# Shuttle reports across crew changes

One tick covers a single leg of an eight-leg shuttle route. The five fields hold passengers aboard, boardings and passenger-minutes for the open shift, and the corresponding two totals for filed shifts. Each stop sees 8 to 15 boardings. After departures and arrivals, 24 to 31 passengers travel for 45 to 60 minutes.

Each leg adds its boardings and the new passenger count times its duration. Crews change after legs two and six. The outgoing crew files both totals including the just-completed leg, then clears the open counters. Passengers remain aboard. The opening shift includes the previous circuit’s last two legs.

Passenger changes telescope to zero each circuit. Open counters reset every four legs. Filed counters grow linearly because each contribution transfers once. Even the coefficient on the initial passenger count accumulates at most 60 per tick. The model repeats a fixed demand pattern without delays or capacity decisions.
