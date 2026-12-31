# Short routes through a shared manual

I found no correctness defect by inspecting `native/reach/AA/candidate.rs`. I did not run Rust. Tarjan numbers components sinks first. A component reaches every component closed during its root's search and the least reachable ID propagated from earlier visits. These bounds settle some queries immediately. For the rest, increasing IDs in the oriented graph ensure all predecessor bits arrive before expansion. Up to 128 searches share each expansion.

At n = 4,096 the first request starts on page zero. Its traversal closes the manual, exercises and final page before any launcher. Each of 1,023 launchers reaches a distinct exercise through a briefing that also links to page zero. Each exercise ID lies strictly between the final page's ID and the first ID assigned during that launcher's search. All these queries need propagation. Equal endpoint counts keep it forward.

Discovery and graph construction each inspect 23,539 edges. Every batch reaches all 4,096 introductory pages with four edges each. Eight batches imply at least 178,150 edge inspections overall. Breadth-first search stopping on discovery inspects 2,047.

Try two edge inspections per request. Accept witnessed paths and send unresolved requests to AA. Longer routes can waste both probes on every request.
