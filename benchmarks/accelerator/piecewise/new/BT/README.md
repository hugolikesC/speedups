# Service credits for a rendering queue

A batch of n rendering tasks arrives together. One worker starts a task each minute in arrival order. Task x has waited x minutes at dispatch. Just before it starts, n minus x tasks are still waiting, including that task. Their combined wait is x(n − x) task-minutes.

Each task earns a standard rebate in whole service credits. A larger rebate replaces it when combined wait meets a threshold set between 12 and 21 percent of n² task-minutes, rounded upward. The threshold can be crossed as the queue ages and crossed again as it drains.

Delay compensation is separate. Minutes through the grace period are free of compensation. Later minutes earn a fixed rate, increasing after an escalation deadline while preserving credits already earned. The total counts credits across the batch. This synthetic policy assumes constant service intervals, no cancellations and no later arrivals.
