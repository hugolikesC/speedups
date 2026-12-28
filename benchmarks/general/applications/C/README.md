# Grocery shelf replenishment board

The display lists the 20 shelves missing the most units from their target stock. A lower shelf ID wins a tie. Each message replaces the reported shortages for a few shelves. An empty message still requests the entire current board.

For example, suppose the first four shortages are 2, 7, 7 and 5, with zero elsewhere. A two-place board shows IDs 1 and 2. Raising shelf 0 to 7 puts IDs 0 and 1 on the board. Changing shelf 1 to 1 and shelf 3 to 9 in a single batch gives IDs 3 and 0.

## Synthetic store

`cases(seed)` models 25 aisles of 120 shelves. Each shelf holds one to eight cartons of 4, 6, 8 or 12 units. The initial shortage is the smaller of two uniform draws from zero through shelf capacity, making small shortages more common.

The first of 60 requests opens the display. Each subsequent request models a basket with probability 70%, an aisle refill with probability 20%, or an idle refresh with probability 10%. A basket draws up to five shelves, skipping duplicates and empty shelves, and takes up to three units from each. A worker in one aisle prioritizes how many whole cartons fit, refilling up to three shelves. The display ranks individual units across the store. The board receives initial shortages and the board size, followed by one batch at a time.

## Online implementation

`special(initial, k)` makes an independent board. Its `apply(batch)` method records all edits. If every changed shelf ranked below the previous last place and still falls below that cutoff, the displayed shelves and their order are unchanged. The test compares both the score and ID. Even edits that leave the board alone are kept for later requests.

Small shortages fit in a byte array in ID order. To rebuild, the board searches for each score in descending order, resuming each byte search just past the last match. This visits ties in ascending ID order and stops after k matches. The previous maximum and incoming scores give a safe upper bound even if the leading shelf was refilled. A score outside 0 through 255 switches the board to a list and stable heap selection over IDs in ascending order.

Setup copies the scores. When storage stays the same and all edits stay below the old cutoff, only the edits need inspection. Rebuilding may scan the array once per score level examined. Wide gaps and frequent changes near the top can make those scans costly. Earlier replies are immutable.

Run `python3 -B check.py` with Python 3.10 or later. It checks every reply against stable full sorting, including saved replies and two instances receiving updates in opposite orders. Extra cases cover ties, dense updates, signed scores, representation changes and boards showing one or all shelves.
