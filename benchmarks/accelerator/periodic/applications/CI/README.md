# Weekly capacity at a cabinet door workshop

One tick is a workday. The five shifts repeat from Monday through Friday. The first four fields count doors awaiting bonding, curing overnight, ready for finishing and completed since the start. The last two accumulate the closing queues before bonding and before finishing, in door-days. Required curing time is excluded from waiting.

Arrivals join the first queue before the bonding crew takes its daily batch. Yesterday’s batch enters the finishing queue before completed doors leave. The integer seed varies Monday demand, midweek bonding capacity, Friday finishing capacity and opening stock.

The first queue can fall at most two doors below its Monday opening and the second at most three. Both start with at least four and have nonnegative weekly changes. Thus planned quotas remain feasible. Queue sizes grow at most linearly and cumulative waiting grows at most quadratically. The model assumes fixed staffing, unlimited storage and no weekend production.
