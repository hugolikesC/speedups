# Reading a range total on first use

The reader imports nothing and retains no plan. It marks space-delimited for keywords before removing spaces, so names containing for remain intact. Each clause has one opening parenthesis. Its fixed inrange prefix identifies the end of the index name. A local dictionary holds integer parameters and immutable index leaves. Repeated bound terms add to the same column.

The expression scanner reads one operand at a time. At an operand boundary a minus starts a decimal literal. After a value it means subtraction. Products accumulate immediately from the left. The scanner finishes each product before joining it to the previous additive prefix. Parentheses save and restore these partial results.

Work is linear in source length plus output size under the stated limits. The shortcuts rely on valid ASCII syntax and the restricted operators. Callers must validate other input separately.
