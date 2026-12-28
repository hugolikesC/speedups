# Recovering case packer mode and fill at handoff

A reporting system receives short logs from carton packers. For each log it knows the starting mode and the number of cartons already in the open case. It needs the same two facts at the end, in log order. Each packer works independently. A full case leaves immediately and the next case opens empty.

States 0 through 5 give the fill in six-carton mode. States 6 through 17 give the fill in twelve-carton mode plus six. Each byte in the log records one outcome.

| Byte | Effect |
| --- | --- |
| 0 | Place one carton and open a new case if full |
| 1 | Divert a carton before packing, leaving the fill unchanged |
| 2 | Unload the open case and keep the current mode |
| 3 | Load the six-carton format with an empty case |
| 4 | Load the twelve-carton format with an empty case |

Both format selections reset the fill even when reloading the same format. For example, start in state 4 and read `0 1 0 4 0 2 0 0`. Two placements finish the six-carton case. The line switches to twelve, places one carton and unloads that case early. Two further placements leave state 8, a twelve-carton case holding two cartons.

## Inputs

`cases(seed)` draws 120 independent logs of 280 to 400 events with a local random generator. Each mode is equally likely at the start and the starting fill is uniform within that mode. Synthetic event probabilities are 97.5% placement, 2.2% diversion, 0.2% early unload and 0.1% format selection, split evenly between formats. The model assumes complete, ordered observations. It excludes counts of finished cases and the reasons for diversions.

## Manual calculation

`special` uses reverse byte searches to locate the last format selection. Only a later selection of twelve can supersede the last selection of six. With no selection, the starting state still matters. The unload row of the table gives the empty state for the active mode. A later unload discards any earlier fill.

Every remaining placement advances the fill by one modulo the case size. A byte count over that suffix gives the final fill without making a slice. Three searches and one count can each scan the log. Auxiliary storage is constant per log beyond the results. This calculation depends on the stated event meanings and state encoding. It would need revision if unloading changed the format or filling a case required a separate release event.

Run `python3 -B check.py` with Python 3.10 or later. It compares chronological table replay, an independent packing model and the manual calculation for both seeds, every log up to four bytes from all 18 states, empty inputs, long logs and retained answers.
