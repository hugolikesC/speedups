# Renewable supply choices

`workload.cases(seed)` creates two synthetic planning sessions. A sample contains the initial input tuple, question count, a pure `compute(q, read, ask)` function and an ordered list of edits and requests. Each edit replaces inputs before any requests are answered. Repeated questions retain their positions in the result.

## Park power options

A pop-up event needs one venue. The map compares 96 candidate sites in eight districts. Each site tries its solar canopy, then a wind allocation shared by four sites, then the district’s battery cart. The first available source that covers the whole load wins. Source zero is a valid answer. A missing route returns `None`.

The 352 inputs hold 128 availability flags, 128 forecasts and 96 loads. The 328 questions cover source capacities, choices before and after allowing a cart, and the number of feasible venues per district. The totals count alternatives for a single event. They do not promise simultaneous service at multiple sites.

A planner tests an outage scenario in each district. A screen shows five or six districts, their map pins and a detail card. The forecast for a closed canopy changes while the map uses wind. A wind outage then leaves the cart one unit short. A cart update arrives between views with no requests. Reopening the canopy reveals its lower forecast, so the cart is still needed. Increasing the load by one unit, restoring wind and revising the solar estimate each change the answer. The planner resets the scenario before moving on.

## Renewable event budget

Sixteen projects compete for a shared allotment of 0–48 energy units. An enrolled project can use full service if its group has supply, or run a smaller activity on a portable kit if available. Either mode consumes units and earns integer benefit points. A project can also be skipped.

The 100 inputs describe four group switches and six fields per project. The first 32 questions return mode costs or `None` when unavailable. The following 784 questions give the best benefit for each project prefix and budget. Skipping preserves the budget. Funding one mode adds its points and subtracts its cost. All three choices continue with the preceding prefix, so a project cannot be funded twice.

Two charts compare a changing shortlist with the full programme. The proposed budget also appears as a headline. Twenty planning days each include an opening roster, a group outage with revised costs, new attendance estimates and portable kit assignments, then restoration with late enrolment changes. Broad edits can change many downstream choices.

## Verification

Run with Python 3.10 or later and the standard library.

```sh
python3 -B -bb check.py
```

| Case | Seed | Frames | Requests | Distinct questions across frames | Maximum depth |
| --- | ---: | ---: | ---: | ---: | ---: |
| Parks | 1 | 88 | 5,880 | 17,629 | 4 |
| Parks | 2 | 88 | 5,880 | 17,354 | 4 |
| Budget | 1 | 80 | 3,376 | 50,404 | 17 |
| Budget | 2 | 80 | 3,346 | 49,492 | 17 |

Each question counts once per frame in which it runs, including nested calls. The checker counts requested work before checking every remaining question. It scans raw capacities independently for the park map and builds a forward table of exact spending for the project plans. Depth includes the requested question and follows dependencies even when a child was already evaluated.

The units, benefits, availability and edits are invented. The cases omit physical power flows, battery charging over time and operational scheduling. The counts describe workload shape only.
