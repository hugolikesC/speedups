# Shortlisting a new arithmetic method

Curve 1.0.0 reduces each interval to at most nine samples. The original evaluator recomputes the conditions for every sample, allocates temporary integers and uses the highest degree anywhere in the tree. This experiment asks whether reducing that work matters after input handling.

## What is fixed before timing

Use the released [source](../main.go) as the baseline. Link 24 candidate functions in the same binary, with the same validated tree, comparison cuts and exact answer requirement. The checks may expose the new inputs but the selection rule cannot use their timings. Do not tune on results from the second family.

- **Arithmetic** starts from the decoded immutable tree and includes sorting or replacing the cuts, setup, arithmetic and result creation. Each call receives an independent slice of the original unsorted cuts. Preparing the copy falls outside the timer.
- **Checked** includes the original reader, parsing, all input checks, computing the cuts, arithmetic and result creation from a JSON byte slice. The input is in memory. Starting a process, reading a file, formatting the answer and verifying it fall outside both timers.
- Use 24 prior applications for selection and 24 new generators for transfer at 8, 200,000 and 10¹⁵ positions. Each pass has 144 jobs. For each job, shuffle all 25 methods in both modes together in nine blocks. Reverse job and method order on the second pass. Record every result and verify every answer.
- Rank the 24 candidates by total checked time on the first pass of the prior applications, then by code. Use the sum of the 72 job medians. Apply the same candidate on every subsequent job. The original method remains a control.
- To recommend the new calculation for further integration require a checked gain of at least 1.10× on both transfer passes and at most 10% extra aggregate time in any length group on either pass. Publish losses, even if this threshold is met. A gain inside a process does not establish a launch improvement.
- Run allocation checks independently of the timing experiment. Use a fresh input for each job and avoid permanent state. The test executable sets the Go scheduler to one processor. The ordinary garbage collector remains enabled during timing.
- Require all 25 methods to pass 1,296 earlier inputs, 3,456 additional generated cases, 96 manually designed cases, and 720 application cases before timing. These checks include preservation of input values after overwriting the answer. Reference methods use independent sign searches and the checked Python implementation. Small cases include literal loops. Record any detected issues and resolve them before collecting times.
