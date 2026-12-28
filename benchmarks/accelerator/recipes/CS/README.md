# Plan the next work round at library desks

A library receives a complete byte snapshot of its dispatch board at every refresh. A dot marks a free ticket slot. The first desk uses A for preparing a booked room, B for pulling a requested hold and C for replacing a shelf label. The next desk uses D, E and F in the same order, continuing through X for eight desks. Ticket positions carry no priority.

The input pairs a tuple of whole minutes available per desk with a nonempty tuple of snapshots. Each snapshot gets a fresh plan against those budgets. Fit as many room setups as possible at 15 minutes each, then holds at five minutes each, then labels at one minute each. Each desk spends only its own minutes. The reply for each refresh lists the three planned counts per desk in code order.

For example, a desk with 30 minutes and two room setups has no time for holds. If a hold disappears and one room is subsequently cancelled, the new plan must use the reduced hold count. Planning never consumes a ticket. Completions appear in later snapshots.

## Combining the operations

The direct loop counts ticket codes with built-in byte operations and skips categories that cannot fit. The document reducer counts every code and adds corresponding counts when merging fragments. Any byte boundary is safe because each ticket occupies exactly one byte. The first summary initializes the queries. Later summaries supply absolute replacements only for counts that changed, so moving a ticket need not invalidate any question.

Each desk's hold question asks how many rooms fit before deciding whether to read the hold count. The label question asks about holds only when at least five minutes remain after room setups. It skips the label count when no minutes remain. Changes to unread counts still reach the query inputs and become visible as soon as the budget allows.

The local stream polls the same board through arrivals, completions and idle intervals. It can reuse unchanged byte regions and answers at unaffected desks. The turnover stream starts fresh rounds with independently filled boards. Matching fragments, comparing summary entries, validating requests and tracking dependencies all cost work. With frequent replacements or cheap byte counts these costs can outweigh reuse.
