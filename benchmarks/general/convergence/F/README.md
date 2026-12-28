# Rental desk status for reusable display kits

A lending desk imports one short history per display kit. It needs the final status of every kit in input order. The state is the sum of four independent flags. A value of 1 means out on loan, 2 means booked for the next loan, 4 means an inspection is due and 8 means an accessory is missing.

Each message updates only the fields it reports. A kit can already have a booking while out on loan. A late report still applies in arrival order. The table defines an outcome for every state and message, including unusual sequences.

| Code | Message | Effect |
| --- | --- | --- |
| 0 | Book | Set the booking |
| 1 | Cancel | Clear the booking |
| 2 | Issue | Mark out on loan and consume the booking |
| 3 | Return | Mark back at the desk and require inspection |
| 4 | Pass inspection | Clear inspection and missing accessory flags |
| 5 | Report shortage | Clear inspection and mark an accessory missing |
| 6 | Replace accessory | Clear the missing accessory flag |
| 7 | Reconcile stock | Confirm a complete, unbooked kit on the shelf and clear all flags |

For example, start at 2 and process codes 2, 0, 3 and 5. The states are 1, 3, 6 and 10. The kit is now booked and missing an accessory. A stock reconciliation would reset it to zero.

## Inputs and method

The generator produces 120 independent histories of 280 to 400 messages. Initial states can start mid-loan. Later messages follow the current status, with occasional cancellations, shortages and replacements. Each step has a 0.003 probability of a stock reconciliation.

The manual implementation derives two masks per event on each call. The output for state zero identifies flags forced on. Comparing that output with the output for state 15 identifies flags left unchanged. This works because each field is set, cleared or preserved independently.

Read events backwards and take the last assignment to each field. Once every field has an assignment, earlier messages cannot affect the answer. Unassigned fields come from the initial state. A history containing only bookings may require a full scan. This method would need revision for toggles, conditional assignments or requests for intermediate states.

Run `python3 -B -bb check.py` with Python 3.10 or newer to compare complete answers with chronological replay.
