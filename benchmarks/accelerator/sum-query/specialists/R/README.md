# One pass over each cafeteria category

The fixed query selects an entrée, a side and a drink independently from `entrees`, `sides` and `drinks`. Each physical row contains daily price, monthly food cost, monthly labour cost and a vote weight. The row contributes 20 times the price less both costs. A bundle receives one discount of 300 cents.

For the partial bundles, keep the sum of their weight products M and their weighted contribution B. Start with the empty bundle at M = 1 and B = −300. In the next category sum the votes V and the row contributions multiplied by their own votes C.

Each previous contribution repeats with every new vote. Each new contribution repeats with every previous weight. The combined balance is therefore B × V + M × C, and the new weight sum is M × V. If M vanishes, B can survive, but only later vote sums matter.

The algorithm uses linear time and constant auxiliary integer storage, preserving duplicates and signs. An empty category gives zero. Compatibility filters would invalidate the independence assumption.

Run `python3 -IBS -bb check.py path/to/workload.py`.
