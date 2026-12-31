# When two sparse steps fill every column

Each update row reads at most half the state. After two ticks every output
depends on every input. A solver that reserves only the columns present in
either original row loses contributions through intermediate fields.
Multiple paths to one column must add with their signs. The second step
also transforms the first step's offsets.

The checks perturb each input separately and compare paired updates with
literal execution. Keeping only the original columns gives a wrong final
answer in all eight cases. Two further ticks restore a diagonal map in one
case and erase all dependence on the initial state in another.
