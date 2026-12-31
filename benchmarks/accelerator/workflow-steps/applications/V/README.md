# Replaying café tickets at a service counter

Each state identifies the next stage of a ticket at a single-barista counter. One step finishes that stage and adds its busy time in whole seconds. An answer gives the next stage ID and total seconds spent. For example, 12 seconds taking an order and 24 preparing it leave handoff next, with 36 seconds charged.

The synthetic menu ranges from a quick pour to a milk drink with a pastry. Very small examples bundle several tasks. Each counter repeats a regular sequence of tickets. Optional group orders take a separate route before joining the regular queue at a ticket boundary. Requests begin at queue heads, ticket starts or checkpoints during preparation.

The model assumes serial service with fixed stage durations. It omits idle time, simultaneous work and new arrivals. Long replays explore repeated work under a fixed schedule and do not predict customer waiting times.
