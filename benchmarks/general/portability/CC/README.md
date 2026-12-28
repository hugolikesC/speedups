# Routing support tickets after device uploads

Store service desks record support requests locally. The central inbox
routes each ticket when its device uploads it. The response deadline runs
from the original submission, so a delayed upload can arrive overdue.

## Input

`cases(seed)` returns two batches named `ordinary` and `adverse`. Each is a
pair of a tuple of tickets and an empty request tuple. Each ticket carries
its own settings. The router makes no assumptions about earlier tickets
from the same device.

| Index | Integer field |
|---|---|
| 0, 1 | Nonnegative terminal number and positive local sequence number for tracking |
| 2, 3 | Submission and receipt in whole UTC minutes from a common origin, with 0 ≤ submission ≤ receipt |
| 4 | Topic code from 0 through 3 |
| 5 | Impact code, with 0 for routine, 1 for degraded service and 2 for blocked work |
| 6 | Language code from 0 through 3 |
| 7 | Reply setting, with 0 for written only and 1 for callback preferred |
| 8 | Minutes to add to UTC for local time, from −720 through 840 |
| 9, 10 | Local opening minute from 0 through 1439 and daily staffed duration from 1 through 1440 minutes |

## Routing

`compute(row)` returns the skill group, queue, release minute and original
deadline as a tuple of integers. The skill group is four times the topic
plus the language. Routine, degraded and blocked tickets have 480, 120
and 30 minutes respectively.

* At or after the deadline, release the ticket immediately to queue 2
  for overdue work.
* For a preferred callback, choose queue 1 if a staffed minute is
  available from receipt up to but excluding the deadline. Release it
  at the first such minute.
* Otherwise use queue 0 for an immediate written response.

Daily windows include opening and exclude closing. They may span midnight.
Offsets stay fixed. The policy assumes written and overdue queues are
always available and ignores holidays, staffing capacity and waiting times.

## Batches and checks

Both batches use 64 synthetic terminals with three to seven tickets each.
Ordinary uploads arrive in device groups with delays up to 45 minutes.
After an outage, the adverse batch drains up to six hours of backlog in
rounds across devices, receiving 48 records per minute.

`special(rows, requests)` unpacks each row and computes the next opening
by modular arithmetic. It scans the batch once, collecting answers in a
list before converting it to a tuple. Time and space are linear in the
ticket count. Run `python3 -B check.py` here to compare both routers against
a minute-by-minute search, including overnight windows and exact deadline
boundaries.
