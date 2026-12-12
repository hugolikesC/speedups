# Calculation graph selection

**Use F across all 24 test streams on both interpreters.** Use the same engine for the four catalog histories and for the primary [complete application trial](../pipeline/PLAN.md). The [development recording](development.json) gave F the smallest sum of stream medians at 30.107 ms on CPython 3.13.18. D came second at 35.917 ms. The simple change-tracking sweep A took 48.433 ms. The [recorded choice](choice.json) ties these totals to that specific development file.

The [selected evaluator](F/README.md) drops unused calculations and follows pending changes using bits in a Python integer. It can reuse a schedule after a previous traversal reached every descendant. It also has a fallback to recomputing a suffix. An early stop requires an unchanged value of the same type. Repeated inputs and output slots retain their original order.

The six candidates and two full traversals each passed [3,207 independent checks](G/README.md) with bytes comparisons enforced on CPython 3.10, 3.13 and 3.15. The [plan](PLAN.md) predates the first comparison. The test generators remain separate from the selection process. The label F in the JSON study refers to an entirely different algorithm.
