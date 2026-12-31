# Waiting time in a web shop email queue

A web shop shares one batch sender between order confirmations, shipping notices and return receipts. The four-minute schedule serves orders, shipping, orders again and then returns. Each department has a separate backlog and a cumulative count of messages sent. The seventh field measures waiting time in message-minutes.

Each tick charges one minute to every message already queued. At the end of the minute the selected department sends its whole backlog. New messages enter immediately afterward, so none can leave during its arrival tick.

The arrival profile repeats every four minutes. Each queue clears at least once per period and receives at most 20 messages per minute. After one period its contents depend only on the arrival pattern. All later periods add fixed totals, so the affine maps grow at most linearly. The forecast excludes retries, capacity limits and changing traffic.
