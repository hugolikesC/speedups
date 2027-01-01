# Independent checks for slow loops

The [plan](PLAN.md) describes four types of ordinary Python functions. Each of the 24 [initial examples](applications) and 24 [alternative spellings](transfer) has three ways to answer the question.

- In each folder, `workload.py` supplies an input generator, the ordinary `total` function and a separate `check` for modest input sizes.
- Another contributor received the workload and wrote `specialist.py`. Its `total` function uses the problem's structure to handle up to a quadrillion positions. It is a reference for that particular input contract. Correctness on those generated inputs says little about other arguments.
- Each family has six examples per collection. The families count shared events on two timetables, sum a cost per printed digit, follow a weighted route through a table or charge a price that depends on an integer comparison. The [24 sets of compatibility cases](cases) include rejected inputs and errors.

The reference authors could read the corresponding ordinary program. They had no timing results and no access to the new wrapper during the assignment. They may still have chosen similar mathematics. Checking each ordinary program with a separate small calculation helps catch shared misunderstandings.

The file [candidate.sha256](candidate.sha256) records the Python reader and arithmetic chosen before inspecting the results for the second collection. Both collections were designed around the intended features. The second asks how syntax affects coverage, with different names and expressions and with changes to statement order. It does not estimate how common such functions are in real projects. No program or input is removed from the comparison for failing to qualify.
