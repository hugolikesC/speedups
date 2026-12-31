# Summing short lists of costs

For up to sixteen positions, the evaluator visits the tree with the active indices. It normalizes each comparison to equality or an inclusive upper bound using exact integer arithmetic. A mask counts matches. Literal branches need only that count for their subtotal. Other branches receive their selected indices in order.

Addition and subtraction can combine subtotals immediately. Products need corresponding values at each position. In that context, a constant stays a single integer and a varying child returns a short sequence. Merging selected values in mask order keeps both factors aligned. Multiplication by a constant can scale the whole subtotal.

Inputs must already be valid. Mixed branches still allocate temporary lists. For very short inputs, this overhead can outweigh fewer interpreter calls.
