# Restarting a library reminder queue

A library network compares possible restart minutes after a messaging outage. Each minute has the same number of simulated startup and gateway delays. Each sample admits loan reminders ready at or before its cutoff. Some reminders were already waiting when service stopped.

A contact profile supplies the time to deliver the first title and the extra seconds for each additional title. One email covers all titles. Text segments and recorded calls may take longer. The reminder deadline is its release time plus its delivery allowance.

Group by restart minute. Count reminder and sample pairs. For each pair, multiply seconds remaining at completion by the number of titles. Divide both totals by the sample count to estimate backlog size and net title-seconds remaining at that restart. Early deliveries can offset late ones, so this score cannot count missed deadlines. The model assumes parallel delivery and excludes subsequent arrivals.
