# Print shop engine occupancy

Each job reserves one to four print engines. The histogram reports how many ticks the shop spends at each number of busy engines, including idle time.

Three banks have four, two and one engines respectively. Each bank handles one order at a time through a shared feeder. A waiting order goes to the first available bank. Short proofs, standard runs and bulk orders use different sheet counts. Each additional 1,200 sheets can bring another engine into service, up to the bank limit.

Paper changes require setup. Jobs and their setup must fit before lunch or closing. Only printing counts toward occupancy. Each controller supplies its log in local order.

One tick spans an equal fraction of the period from opening to final completion. Flooring both boundaries preserves handoffs but can hide short jobs. The model assumes queued demand and fixed throughput. The dense reference is for small horizons only.
