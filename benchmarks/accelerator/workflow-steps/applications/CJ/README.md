# Stock movement in shop return-label printers

A shop forecasts paper movement on printers that cut return labels from continuous stock. Each printer repeats a batch of label lengths. A state identifies a specific phase in that batch or a setup action.

Printing advances the stock by the label length. The printer then feeds a short distance to present the label at the cutter and retracts that same distance. A complete cycle advances by the sum of the label lengths. A forecast starting at retraction can report negative movement. Tiny configurations combine phases.

Roll changes, jam clearance and wake-up share an alignment step before printing resumes. Requests sample these entry points and ongoing phases. Each answer gives the next phase and net movement in millimetres after the requested actions.

The model assumes a fixed batch pattern and unlimited stock. It excludes unexpected interruptions and elapsed time.
