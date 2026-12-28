# Occurrence lookup with projected values

The reviewed index transfers well to immutable columns when requests
revisit shallow ranks for a few labels. Its strongest limitation is that
every position still needs projection to a value. When the payload is
fixed, storing the value on discovery avoids that indirection. A dense
export can also pay for speculative scans and then a full position index.

The challenger processes requests in order and specializes by storage.

- Logs are split in blocks ending at the first LF at or beyond 2048
  bytes. Materialized lines can be returned directly. The final block
  preserves empty trailing lines. A single early read can split too much.
- Byte codes address 256 cursors directly. Each cursor appends actual
  ticks only up to the requested rank. A code can traverse the event
  stream once. With many late codes, grouping all ticks can cost less.
- Bounded queue pages share the first 128 grouped records. Per-queue
  seeks supply missing records beyond that prefix. An initial unlimited
  page uses eager grouping. A later unlimited extension or a scan budget
  exhausted after twice the column length triggers full grouping on
  demand. One last extension can overshoot by a column. A lone request for
  all records of a rare queue can favor a direct seek.

For seeds 1 and 2, the first log block contains 98 lines where 48 suffice.
The gap requests require prefixes totaling 134 and 133 ticks across five
codes. Queue pages need 9 and 4 additional matching records beyond the
grouped prefix, though a missing queue still requires a suffix scan.
The two exports return all 804 and 894 source records respectively.

All tables are local. These choices rely on stable data as well as stable
labels. Changing projections independently favors reusable positions.
No elapsed-time result is inferred from work counts.

Run `python3 -B check.py /path/to/trial.py` with the inspected source.
The checks compare complete ordered answers and exact recursive types
against a separate oracle and all three submitted functions.
