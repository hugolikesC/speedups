# Ferry terminal batches

One loop dispatches the four fixed calculations without helper imports. Sailing numbers start at 101 and increase by three, giving direct row indices. A cubic sum covers every ride leg. Boarding reads intake constants directly from the schedule, avoiding a separate list and partial slice. Each station’s departures equal its initial count plus arrivals minus remaining riders. Their sum gives passenger-minutes because everyone advances each minute.

Connections use one prefix array for the numbered loop. This assumes the generated feeder routes, zero initial counters and at most three stations.
