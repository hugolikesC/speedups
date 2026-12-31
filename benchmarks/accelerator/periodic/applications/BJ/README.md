# Overnight inventory at a dispatch warehouse

One tick covers a day, starting on Monday. The six fields count cartons on the receiving dock, on shelves and staged for dispatch, followed by cumulative receipts, dispatches and carton-nights. One carton anywhere in the building at closing adds one carton-night.

Yesterday’s staged cartons leave today. Yesterday’s receipts move onto shelves before staff pick today’s orders. New deliveries wait on the dock. Tuesday, Thursday and Sunday deliveries each cover the next block of picks. The week starts with a shelf reserve, Sunday’s delivery and Sunday’s packed orders.

The seven-day schedule repeats. Daily operations replace the dock and staging balances. Weekly receipts equal weekly picks, so after one cycle even a different starting stock would repeat at weekly boundaries. The cumulative counters and coefficients of repeated weekly transformations grow at most linearly.

The model assumes reliable deliveries and fixed demand. It allows no shortages, substitutions or storage limits.
