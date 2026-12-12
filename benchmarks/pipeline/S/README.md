# Workspace rollout report

A reporting service is switching 120 workspaces to a new renderer. After each event an operations dashboard needs the status of every workspace, the number active in each of ten deployment cells and the fleet total. Workspace names stay fixed. A workspace's bucket is a stable integer from 0 to 99.

Use `app.case(seed)` to get `(initial, nodes, targets, names, frames)`. Create the independent baseline with `service = app.direct(initial, names)`. Pass each replacement dictionary to `service.apply(edits)` in order, starting with the empty first frame. Every response is a complete compact ASCII JSON array of name and value pairs in Python string order, followed by one LF.

## Decision order

The first applicable rule wins.

1. A fleet pause gives every workspace `paused`. Otherwise an unavailable cell gives its workspaces `offline`.
2. A manual hold gives `held`. A connector below the minimum build gives `upgrade`.
3. A pilot exception gives `active`, bypassing the plan and percentage checks.
4. Starter workspaces receive `plan` unless starter access is enabled.
5. A bucket strictly below both the fleet percentage and the cell ceiling gives `active`. The rest are `waiting`.

A 100 percent fleet rollout still respects the cell ceilings. Onboarding upgrades the plan and connector as needed and removes a temporary pilot exception. A manual hold stays in place until explicitly removed.

## Data and implementation

The first four slots hold the master switch, minimum build, rollout percentage and starter switch. Each cell has an online flag and a ceiling followed by twelve records of build, tier, bucket and optional pin. All 504 inputs are integers, strings or `None`.

The graph shares the service state and exposure limit within a cell. It evaluates the connector and pin, plan, and bucket rules separately, resolves each status, then counts active workspaces. All 511 nodes contribute to the 131 outputs. A full traversal over 112 frames makes 57,232 callback evaluations.

The direct implementation stores the current inputs, fixed record offsets, a name permutation and a JSON encoder. It computes each cell's limit once, checks rules in priority order and recomputes all counts and output bytes on every request. Distinct names allow sorting once before serialization. A fresh list of scalar pairs cannot contain a cycle, so the encoder skips circular reference checks. No response is cached.

## Verification

Run `python3 -B check.py` in this folder or pass the script path from any directory. Python 3.10 or newer suffices. The checker compares every byte against a full graph traversal and tests a hand-calculated policy sequence, including conflicting exceptions, exact boundaries, recovery and escaped names. It also checks eligibility and counts for 108 record variants under 72 shared settings, covering 7,776 combinations.

After the first frame there are 95 single-workspace notifications, nine fleet edits, three cell edits and four polls. Some notifications repeat the current value. The synthetic stream includes no network, persistence or concurrent writers.

| Seed | Changed input slots | Frames with changed inputs but identical output | All identical consecutive responses | Total response bytes |
| --- | ---: | ---: | ---: | ---: |
| 1 | 101 | 64 | 75 | 504,627 |
| 2 | 99 | 62 | 75 | 504,347 |

Slot changes count each changed field per event. The last column includes the initial response and all repeated responses. These are workload counts with no timing measurements.
