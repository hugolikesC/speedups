# Forecasting signed paper movement

Each printer repeats a contiguous batch. Its last phase points back to the first. Alignment leads to that first phase, and the other setup actions lead to alignment. No printer exceeds 68 states, including at most 66 repeating phases.

For sparse requests, the solver follows setup and records departures until the request ends or a phase repeats. Larger batches use a linear index. Each entry stores its signed movement through the batch end. Setup extends this sum backwards to positions −1 and −2. Requests of length zero or one use direct answers.

Adding the request length to the starting position gives a turn count and destination by division. The total is the starting suffix minus the destination suffix plus movement for complete turns. Each result owns its integer storage. Wide products use arbitrary precision. Work and space are linear in states plus requests under this layout.
