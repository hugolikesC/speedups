# Combined Accelerator examples

These are purpose-built integration examples. Authors knew the public API, wrote both paths and designed their inputs. The new seed changes their data. The collection does not represent a random sample of applications.

**Admission** 99/99 passed both builds with matching evidence. 0 were missing, excluded or failed a check. 0 disagreed across builds. 198/198 paired streams have matching fresh input and answer evidence and complete timings. Each summary uses only those paired streams.

Python is the author's plain solution. Auto uses a new default engine. Reuse and Policy request forced reuse and direct execution on that same integration. Explicit indexes may still remain active under either policy. Times cover setup, every frame, complete answers and synchronous teardown.

## Full-stream costs

Totals sum each stream's median in milliseconds. Ratios compare the named median with Auto on the same stream, then take the geometric mean. Above one favors Auto. Wins, ties and losses compare unrounded Auto with Python.

| Load | Build | Python ms | Auto ms | Reuse ms | Policy ms | Python / Auto | Reuse / Auto | Policy / Auto | W–T–L |
|---|---|---|---|---|---|---|---|---|---|
| local | 3.13 | 118.891 | 117.342 | 117.818 | 197.021 | 0.756× | 1.004× | 1.378× | 39–0–60 |
| local | 3.15 | 108.170 | 112.966 | 113.580 | 190.618 | 0.728× | 1.005× | 1.362× | 37–0–62 |
| turnover | 3.13 | 131.195 | 349.490 | 380.044 | 318.415 | 0.293× | 1.083× | 0.853× | 2–0–97 |
| turnover | 3.15 | 119.484 | 325.002 | 356.957 | 305.038 | 0.291× | 1.096× | 0.861× | 2–0–97 |

| Load | Pairs | Auto wins both | Python wins both | Split or tied |
|---|---|---|---|---|
| local | 99 | 36 | 59 | 4 |
| turnover | 99 | 2 | 97 | 0 |

| Load | Build | Lowest | Python / Auto | Highest | Python / Auto |
|---|---|---|---|---|---|
| local | 3.13 | C | 0.069× | BC | 4.975× |
| local | 3.15 | C | 0.060× | BC | 4.850× |
| turnover | 3.13 | C | 0.036× | CQ | 1.418× |
| turnover | 3.15 | C | 0.030× | CQ | 1.117× |

## Per-example Python / Auto

Cells show 3.13 / 3.15. Values round only for display. A dash means no paired comparison. Small differences may reflect ordinary measurement noise.

| Slot | Task | Local | Turnover |
|---|---|---|---|
| [A](A/example.py) | Dispatch print jobs from the latest two-ink proofs | 0.387× / 0.328× | 0.457× / 0.371× |
| [B](B/example.py) | Print shop proof review by paper at risk | 0.684× / 0.676× | 0.310× / 0.339× |
| [C](C/example.py) | Print shop sheet plans for revised catalogue proofs | 0.069× / 0.060× | 0.036× / 0.030× |
| [D](D/example.py) | Print proof routing from revision notes | 2.413× / 2.596× | 0.741× / 0.751× |
| [E](E/example.py) | Press bookings for approved booklet proofs | 0.189× / 0.191× | 0.055× / 0.061× |
| [F](F/example.py) | Rank press jobs by collection slot once both proofs clear | 0.152× / 0.164× | 0.061× / 0.070× |
| [G](G/example.py) | Print shop proof notes and review queue | 0.110× / 0.099× | 0.037× / 0.032× |
| [H](H/example.py) | Print shop proof release and sheet staging | 0.712× / 0.725× | 0.254× / 0.260× |
| [I](I/example.py) | Print shop proof approvals and sheet tickets | 0.537× / 0.601× | 0.507× / 0.537× |
| [J](J/example.py) | Print shop proof queue by latest press start | 0.330× / 0.335× | 0.258× / 0.272× |
| [K](K/example.py) | Print shop proof queue with page links | 1.335× / 1.364× | 0.414× / 0.446× |
| [L](L/example.py) | Workshop picking lists from bin movements and tool bookings | 1.145× / 0.625× | 0.714× / 0.545× |
| [M](M/example.py) | Stage workshop materials for upcoming tool bookings | 0.636× / 0.688× | 0.296× / 0.339× |
| [N](N/example.py) | Workshop material requests and booked tool slots | 0.071× / 0.071× | 0.039× / 0.036× |
| [O](O/example.py) | Workshop material demand and tool availability | 1.071× / 1.128× | 0.475× / 0.495× |
| [P](P/example.py) | Workshop material runs before tool bookings | 0.721× / 0.671× | 0.179× / 0.180× |
| [Q](Q/example.py) | Community workshop material picks and tool bookings | 0.123× / 0.116× | 0.064× / 0.064× |
| [R](R/example.py) | Workshop bin and tool booking readiness | 1.475× / 1.123× | 0.320× / 0.229× |
| [S](S/example.py) | Workshop kit requests and tool reservations | 0.481× / 0.524× | 0.222× / 0.244× |
| [T](T/example.py) | Workshop material picks and tool bookings | 2.135× / 2.224× | 0.466× / 0.479× |
| [U](U/example.py) | Community workshop material staging for tool bookings | 0.173× / 0.170× | 0.207× / 0.237× |
| [V](V/example.py) | Workshop request cards and routing tag highlights | 1.119× / 1.243× | 0.486× / 0.565× |
| [W](W/example.py) | Theatre scene changes needing extra rehearsal time | 2.397× / 1.838× | 0.870× / 0.810× |
| [X](X/example.py) | Theatre rehearsal priorities from scene change logs | 0.905× / 0.944× | 0.454× / 0.504× |
| [Y](Y/example.py) | Theatre rehearsal bookings after scene edits | 0.352× / 0.370× | 0.257× / 0.264× |
| [Z](Z/example.py) | Rehearsal slots for frequent theatre scene changes | 1.889× / 1.974× | 0.706× / 0.715× |
| [AA](AA/example.py) | Theatre rehearsal priorities for scene changes | 0.226× / 0.235× | 0.085× / 0.094× |
| [AB](AB/example.py) | Choose rehearsal cues by scene change overrun | 1.067× / 1.188× | 0.259× / 0.294× |
| [AC](AC/example.py) | Theatre rehearsal booking with scene changes | 0.301× / 0.244× | 0.182× / 0.138× |
| [AD](AD/example.py) | Theatre rehearsal calls and scene changes | 1.022× / 1.043× | 0.265× / 0.285× |
| [AE](AE/example.py) | Theatre rehearsal calls and scene changes | 1.010× / 0.985× | 0.466× / 0.471× |
| [AF](AF/example.py) | Theatre rehearsal slots ranked by scene change overrun | 0.881× / 0.926× | 0.387× / 0.416× |
| [AG](AG/example.py) | Theatre rehearsal change cards and crew calls | 1.960× / 2.148× | 0.636× / 0.719× |
| [AH](AH/example.py) | Model railway platform assignments and station labels | 0.709× / 0.422× | 0.485× / 0.331× |
| [AI](AI/example.py) | Model railway departure cards needing the smallest type | 0.703× / 0.722× | 0.340× / 0.392× |
| [AJ](AJ/example.py) | Model railway platform cards | 0.162× / 0.158× | 0.043× / 0.042× |
| [AK](AK/example.py) | Model railway timetable and platform cards | 2.926× / 3.046× | 0.488× / 0.503× |
| [AL](AL/example.py) | Proofread model railway departure signs | 0.713× / 0.837× | 0.194× / 0.239× |
| [AM](AM/example.py) | Model railway platform clashes after timetable edits | 0.872× / 0.630× | 0.227× / 0.167× |
| [AN](AN/example.py) | Model railway timetable print preview | 0.297× / 0.306× | 0.099× / 0.092× |
| [AO](AO/example.py) | Model railway departure slips from timetable revisions | 1.225× / 1.288× | 0.188× / 0.205× |
| [AP](AP/example.py) | Model railway departure cards from timetable snapshots | 0.338× / 0.352× | 0.108× / 0.118× |
| [AQ](AQ/example.py) | Model railway timetable proof sheet | 0.831× / 0.883× | 0.273× / 0.300× |
| [AR](AR/example.py) | Model railway running cards with platform highlights | 1.338× / 1.468× | 0.583× / 0.626× |
| [AS](AS/example.py) | Garden exhibit stand allocation and sign printing priorities | 0.875× / 0.600× | 0.622× / 0.517× |
| [AT](AT/example.py) | Public garden exhibit signs by daily audience | 0.670× / 0.716× | 0.322× / 0.363× |
| [AU](AU/example.py) | Garden exhibit label printing and rail allocation | 0.349× / 0.360× | 0.257× / 0.264× |
| [AV](AV/example.py) | Garden guide exhibit sign printing and rail allocation | 4.384× / 4.455× | 1.031× / 1.082× |
| [AW](AW/example.py) | Garden exhibit sign printing and display space | 0.360× / 0.394× | 0.139× / 0.155× |
| [AX](AX/example.py) | Public garden exhibit signs and mounting queue | 0.766× / 0.738× | 0.132× / 0.146× |
| [AY](AY/example.py) | Garden exhibit signs and bench space on a circular route | 1.118× / 1.064× | 0.582× / 0.502× |
| [AZ](AZ/example.py) | Garden exhibit stands and printed signs | 0.552× / 0.558× | 0.155× / 0.156× |
| [BA](BA/example.py) | Garden exhibit bench loans and sign printing | 1.045× / 1.071× | 0.414× / 0.451× |
| [BB](BB/example.py) | Garden exhibit sign printing and stand allocation | 0.730× / 0.785× | 0.512× / 0.500× |
| [BC](BC/example.py) | Garden exhibit layout and gate highlights for printed signs | 4.975× / 4.850× | 0.909× / 0.894× |
| [BD](BD/example.py) | Museum catalogue and gallery staffing shortfalls | 0.851× / 0.585× | 0.583× / 0.451× |
| [BE](BE/example.py) | Find gallery labels for a printmaking trail | 2.086× / 2.025× | 0.707× / 0.719× |
| [BF](BF/example.py) | Choose exhibit labels for timed gallery displays | 0.142× / 0.137× | 0.146× / 0.147× |
| [BG](BG/example.py) | Route museum catalogue highlights to gallery label displays | 4.674× / 4.577× | 0.870× / 0.874× |
| [BH](BH/example.py) | Museum gallery caption proof queue | 2.078× / 1.995× | 0.564× / 0.580× |
| [BI](BI/example.py) | Museum display labels due for printing | 1.471× / 1.556× | 0.473× / 0.531× |
| [BJ](BJ/example.py) | Museum gallery display loop preflight | 0.244× / 0.181× | 0.067× / 0.052× |
| [BK](BK/example.py) | Museum catalogue labels and gallery display clearances | 1.873× / 1.858× | 0.591× / 0.583× |
| [BL](BL/example.py) | Museum catalogue edits and gallery display previews | 0.298× / 0.325× | 0.103× / 0.115× |
| [BM](BM/example.py) | Museum gallery labels with the most lines to trim | 0.626× / 0.662× | 0.637× / 0.641× |
| [BN](BN/example.py) | Proof gallery labels and highlight exhibit references | 1.483× / 1.540× | 0.499× / 0.500× |
| [BO](BO/example.py) | Animation render queue - shots with the longest wait | 1.534× / 0.770× | 0.766× / 0.454× |
| [BP](BP/example.py) | Render passes at risk of missing animation review | 0.836× / 0.893× | 0.352× / 0.394× |
| [BQ](BQ/example.py) | Animation studio render queue previews | 0.642× / 0.627× | 0.339× / 0.336× |
| [BR](BR/example.py) | Animation background preview queue | 2.164× / 2.248× | 0.731× / 0.746× |
| [BS](BS/example.py) | Dispatch animation previews for the next screening | 0.340× / 0.335× | 0.106× / 0.116× |
| [BT](BT/example.py) | Render queue for matte and shadow revisions | 0.290× / 0.282× | 0.068× / 0.074× |
| [BU](BU/example.py) | Animation preview queue and background uploads | 0.625× / 0.577× | 0.236× / 0.218× |
| [BV](BV/example.py) | Ordering render jobs for shots and shared backgrounds | 0.988× / 0.984× | 0.260× / 0.280× |
| [BW](BW/example.py) | Queue animation passes after cuts and dissolves | 1.262× / 1.320× | 0.557× / 0.579× |
| [BX](BX/example.py) | Animation studio render queue by remaining tile samples | 0.297× / 0.279× | 0.175× / 0.178× |
| [BY](BY/example.py) | Animation render queue and review holds | 0.917× / 1.009× | 0.329× / 0.387× |
| [BZ](BZ/example.py) | Basketball court handovers after live score and venue changes | 0.558× / 0.401× | 0.403× / 0.289× |
| [CA](CA/example.py) | Highlight court moves and close games in league bulletins | 0.400× / 0.410× | 0.290× / 0.308× |
| [CB](CB/example.py) | Basketball play-in scores and next-round venues | 0.538× / 0.524× | 0.639× / 0.619× |
| [CC](CC/example.py) | League match cards for the most mentioned clubs | 2.925× / 3.067× | 0.741× / 0.755× |
| [CD](CD/example.py) | League desk - next round tipoff delays | 0.377× / 0.330× | 0.124× / 0.115× |
| [CE](CE/example.py) | Five-a-side league schedule and qualifying places | 0.470× / 0.446× | 0.217× / 0.211× |
| [CF](CF/example.py) | League fixture and result bulletin release check | 0.351× / 0.333× | 0.077× / 0.071× |
| [CG](CG/example.py) | League medal games from live court bulletins | 1.342× / 1.367× | 0.243× / 0.257× |
| [CH](CH/example.py) | League fixtures - venue notices and final scores | 0.434× / 0.502× | 0.129× / 0.157× |
| [CI](CI/example.py) | Local league fixture spotlight | 0.874× / 0.843× | 0.369× / 0.346× |
| [CJ](CJ/example.py) | Futsal league bulletin crew highlights | 1.584× / 1.765× | 0.615× / 0.691× |
| [CK](CK/example.py) | Library relief for shelf labels holds and room bookings | 1.990× / 2.070× | 0.799× / 0.795× |
| [CL](CL/example.py) | Library floor service - five jobs to prepare next | 0.466× / 0.522× | 0.353× / 0.393× |
| [CM](CM/example.py) | Library shelf labels hold slips and room booking cards | 1.693× / 1.145× | 0.730× / 0.484× |
| [CN](CN/example.py) | Library relief desks for shelf labels holds and room bookings | 0.825× / 0.892× | 0.483× / 0.499× |
| [CO](CO/example.py) | Library hold shelf labels and room bookings | 0.400× / 0.404× | 0.127× / 0.139× |
| [CP](CP/example.py) | Public library work orders by projected lateness | 3.426× / 3.473× | 0.367× / 0.421× |
| [CQ](CQ/example.py) | Library print queue and late room booking allowance | 3.920× / 2.852× | 1.418× / 1.117× |
| [CR](CR/example.py) | Library shelf labels hold slips and room signs | 1.237× / 1.325× | 0.267× / 0.297× |
| [CS](CS/example.py) | Library desk rounds for room bookings holds and shelf labels | 1.592× / 1.225× | 0.590× / 0.538× |
| [CT](CT/example.py) | Library work board - latest starts | 0.653× / 0.723× | 0.194× / 0.212× |
| [CU](CU/example.py) | Library shelf labels hold slips and room directions | 4.588× / 3.610× | 0.759× / 0.676× |

A match shows agreement with the authored reference on these inputs. Verification does not prove domain correctness. Look at turnover and absolute costs before adopting a combination. Module imports, input generation and verification are separate from these warmed-process calls.

[Plan](PLAN.md) · [Commands](README.md) · [sources](sources.json) · [admit313](admit313.json) · [admit315](admit315.json) · [py313](py313.json) · [py315](py315.json)
