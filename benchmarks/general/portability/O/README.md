# Replaying a support desk dispatch decision

A supervisor wants to review how many chats and callbacks the desk could
start each minute under a proposed overflow policy. Each snapshot captures
the queues before dispatch. The recommendations never change the historical
record, so the answers describe individual decisions. Estimating how the
policy would change later waits would require a new simulation.

Each row has seven nonnegative integer fields in this order.

| Position | Meaning |
| --- | --- |
| 0 | Minutes since opening |
| 1, 2 | Waiting chats and callbacks |
| 3, 4 | Age in minutes of the oldest chat and oldest callback |
| 5, 6 | Free regular and reserve agents |

An empty queue has age zero. Each free agent can start one contact. Use
regular agents first. Once a chat has waited three minutes or a callback
has waited twelve, borrow enough reserve agents to cover the shortfall,
up to the available limit. Give priority to the queue whose oldest contact
has the earlier target deadline. Ties favor chat. Keep that priority for
the whole minute because individual arrival times are unavailable.

Each answer gives chat starts, callback starts, agents borrowed and the
total left waiting. For example, two chats aged up to three minutes and two
callbacks aged up to thirteen minutes compete for one regular agent and
one reserve. The callback deadline passed a minute earlier, so the answer
is (0, 2, 1, 2).

## Inputs and checks

Both histories cover eight hours with morning and midday demand peaks.
Twenty-two regular agents take three to eight minutes per contact. Four
agents pause new starts over lunch. The recorded desk always takes chats
first and never borrows. The adverse history adds three late bursts of
nine to sixteen extra chats per minute. Both histories use the same random
draws for ordinary arrivals, service durations and reserve availability.

The baseline unpacks each row in one loop and allocates capacity using the
nine-minute difference between targets. Run `python3 -B check.py` with
Python 3.10 or newer to compare both implementations with an independent
seat-by-seat allocation, including exact deadline ties and empty queues.
