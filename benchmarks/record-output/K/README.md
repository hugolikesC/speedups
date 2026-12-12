# Worker pools and job queues

`workload.cases(seed)` returns two lists of full snapshots. Each snapshot pairs a table of display names and integer version IDs with a dictionary of the corresponding JSON values. IDs have meaning within one stream. Each poll supplies fresh dictionaries and nested lists, including for unchanged values.

## worker-pool-rollout

A scheduler shows the admission policies of 72 workers across three sites and three services. The eight replicas in each group share a policy until an upgrade begins. The policy includes the release, whether the worker accepts tasks, its limits and its ordered queue subscriptions.

After an initial poll, eight waves upgrade one replica per group in a seeded order. Each wave shows workers draining, then absent, then registered under their old names with the new release. A final poll shows the same state while health checks finish. A draining policy disappears between waves and returns on another replica. There are 33 snapshots containing 63 or 72 names.

## job-queue-turnover

A dispatch board shows six workers and the first 18 waiting positions for each of four busy queues. Each job has a permanent ticket and an immutable two-integer card containing that ticket and its item count. The display name tells the reader which slot holds the job.

There are 24 polls. Between polls, two to six workers per queue finish an assignment. They take the oldest waiting jobs, the others move up, and fresh work fills the remaining positions. A transient failure can send one job per queue to a separate retry service. It disappears for two full polls before rejoining the tail ahead of new arrivals. A job can retry only once. The same 96 names appear throughout, even as most bindings change.

## Reproduction and limits

Run the checks from this folder with Python 3.10 or newer.

```sh
python3 -B check.py
```

The checks cover seeds 1 and 2, deployment transitions, queue order, retries, independent containers and byte-for-byte stability of each version. Output sizes include the initial and repeated polls. They use compact ASCII JSON with names sorted before escaping and one trailing line feed per snapshot.

Both streams are synthetic. The rollout omits live counters. The dispatch board assumes a steady backlog and leaves retry state off the board. Snapshot construction is separate from serialization. No production data or performance measurements are included.
