# Repositioning grain cars between two elevators and a port

One tick dispatches two trains. The scheduled elevator sends its entire loaded block to port and receives the empty block that was there before dispatch. The other elevator keeps its cars. The roster repeats after five to eight exchanges. The ledger already includes an opening east exchange when the roster starts.

The first three fields count cars at the east elevator, west elevator and port. The remaining fields record loaded and empty car trips, loaded and empty car-kilometres, then total train-kilometres. Each car travels the route distance. The two trains together travel twice that distance.

Dispatches permute the three blocks. A train carries at most 77 cars over at most 123 kilometres per tick. No ledger field affects dispatch, so composed coefficients grow at most linearly. The model assumes both trains can run and crews finish loading and unloading before the next exchange.
