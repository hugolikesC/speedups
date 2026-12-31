# Testing replacement buses on a city rail line

During track work, a train terminates at an intermediate station and a bus serves the remaining stops. A planner wants to compare service plans across possible locations for that transfer.

The model numbers stops along one direction of a corridor. Each scenario chooses a destination, a transfer before it and an origin before the transfer. One hypothetical passenger makes each such journey. Fewer than three stops give no qualifying journey.

The seed determines the seconds per rail link, the longer time per bus link and the time needed to change vehicles. The loop adds both travel times and one transfer to a total measured in passenger-seconds. A station pair can appear in several alternative closure scenarios. The result weights each scenario and journey combination equally. It assumes uniform link times and ignores traffic changes, capacity and actual passenger demand.
