# Schedule variance at bookbinding stations

A bindery forecasts how far a line will run ahead of or behind its plan. Each state represents one station processing a batch of books. Leaving the station charges actual time minus scheduled time in milliseconds. A positive balance means delay.

Each line follows a repeating title list. Separate queues of rush orders and reprints can rejoin that schedule at different titles. Stapled, adhesive and sewn books follow different routes. Some batches require inspection before packing. Checkpoint numbers group operations by workstation. A short final record combines the remaining operations.

Batch size, line pace and paper handling affect the variance. Occasional stops add delay. Forecasts start at a batch release or a saved checkpoint and sometimes revisit that position. The plan fixes all delays in advance, so each repeat incurs the same charges. It omits competition for equipment and changes in staffing.
