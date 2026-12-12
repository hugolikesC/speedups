# Skip repeated scans when a byte budget is nearly exhausted

Run `python3 -B challenge.py` in this directory. An earlier transfer left just 1 KiB in a rolling 4 MiB budget. Every incoming checksum job needs 2, 4 or 8 KiB. Each arrival wakes the dispatcher, even though no job can start until the old charge expires.

**Remembering the minimum eligible cost cut a 384-tenant replay from 37.08 to 8.36 ms.** A specialized FIFO finished in 4.53 ms. All four methods released work at identical simulated times. The savings are in local scheduling work. The experiment uses no disk or network transfers.

## Measured replay cost

Median wall milliseconds on CPython 3.15.3, macOS Arm. Each method ran once to warm up and five more times in shuffled order. The full replay includes a new timer-only event loop, controller, queue or workers, all submissions, SHA-256, result delivery and shutdown. Input creation and validation are outside the timer.

| Situation | Jobs | Tenants | FairQueue | OneScan | Retained | Direct FIFO |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Blocked | 384 | 384 | 37.081 | 25.079 | 8.363 | 4.534 |
| Blocked | 64 | 64 | 2.154 | 1.894 | 1.363 | 0.907 |
| Blocked | 384 | 1 | 8.583 | 8.617 | 7.947 | 4.564 |
| Open | 384 | 384 | 7.754 | 7.434 | 8.193 | 5.050 |

In a separate queue test, filling 192 lanes and finding the minimum cost took 0.122, 0.136 and 0.139 ms respectively for the three fair queues. The next 192 appends and blocked polls took 20.866, 12.332 and 0.111 ms. The **111×** gain over a combined scan applies only to that warm loop. It fell to **3.00×** for the full replay. With ample budget the cache added 6% over the original queue. When the second head fit before the first, 384 dispatches took 0.275 ms with the cache and 0.244 ms with the original queue.

## Why the shortcut works

`FairQueue` scans eligible heads for a job that fits. A failed search may be followed by a second scan to choose the next wake time. `OneScan` collects the minimum during the failed search. `Retained` reuses a known minimum until a dispatch, cancellation or cheaper append invalidates it. A cost at least as large as the minimum cannot lower it or remove an earlier head. A cheaper job can be hidden by FIFO order or the bypass limit, so its cost alone cannot establish a new minimum.

The replay uses 16 slots, one arrival every 1/4096 second, 1/1024 second of simulated service and a quarter-second window. The pool can hold the whole batch. The script checks every digest, attempt count and submission, start and finish time against a separate calculation. It also compares 8,000 seeded changes and polls across weighted queues with four bypass limits.

The direct FIFO uses the same controller. It can rely on all queued work fitting after one release and needs no tenant weights, retries or individual cancellation. For general scheduling, frequent dispatches, cancellations or cheaper arrivals can erase the cache advantage.

## Does adaptive admission always help?

A separate simulation uses 96 generated reads, 16–24 ms of modeled service, seed 173 and twelve attempts per job. At a five-slot ceiling, adaptive admission took 477.52 virtual ms versus 1,039.65 for sixteen independent workers. At eight slots the order reversed, with 334.25 versus 289.57 virtual ms. At sixteen slots, sixteen workers took 124.69 versus 228.83 virtual ms for adaptive admission. With only one slot the sixteen workers finished just 76 of 96 jobs. The script reports incomplete batches as counts. Workers given the exact stable ceiling matched or beat adaptive admission at every tested width.
