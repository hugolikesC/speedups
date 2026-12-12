# Follow up the transfer slowdown

This is an exploratory retest on known inputs. The preceding [live stress trial](../RESULTS.md) cut peak Python allocation by streaming. The simplest reader still won all eight large-transfer rounds. Does working in smaller pieces help? Can we also avoid parsing irrelevant directories in Python?

Use the same three generated histories and four project windows. Compare four plans for each job. Keep the first answer and shutdown in the clock. Verify all returned bytes against fresh full evaluation, the earlier digests and an independent count of changed blobs and transferred bytes. Exclude one warm pass. Use two blocks of four balanced rounds as before. Keep the original tree baseline in both sets of four. Tracing uses separate sessions on the eight transfer commits, three per method.

- For physical line counts, compare tree, chunks with the same directory traversal, a persistent Git diff with one whole blob in Python, and a persistent Git diff with chunks.
- For Python outlines, the parser still takes a full file. Compare tree and the previous fused worker with the persistent diff using either direct or reused rows.

The diff path trusts Git for directory changes and reads each requested commit object to validate its ID. It launches two Git processes per session. Tree reads and verifies the directory objects itself through one process. Both paths recompute each received blob ID. The new comparison changes how much metadata is verified. Report that difference alongside the timings. The trial makes no claim about untrusted repositories.
