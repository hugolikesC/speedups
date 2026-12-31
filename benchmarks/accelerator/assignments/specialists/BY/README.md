# Summing carton intake and storage charges

Let b be the initial bench count and n the number of months. At zero months the opening ledger survives unchanged. Otherwise the opening staged batch enters storage immediately. Let s be that batch plus the opening stored inventory. Both contribute for all n months.

Month j receives 24(b + j) cartons, starting at j = 1. Only the last batch remains staged. Summing the earlier batches gives 12(n − 1)(2b + n) transfers into storage. Add s for the final stored count.

Each new batch occupies storage for n − j months. Summing 24(b + j)(n − j) and adding ns gives n[s + 4(n − 1)(3b + n + 1)] additional carton-months. Charge eight cents for each. Receiving costs 75 cents for every new carton, including the last batch. The opening staged cartons incur no new receiving fee.

The formula assumes fixed rates, one extra bench per month and no withdrawals. It allows independent signed opening balances. It uses a fixed number of integer operations and temporaries. Integer sizes grow logarithmically with the horizon.
