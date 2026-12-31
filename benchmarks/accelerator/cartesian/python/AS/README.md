# Summing products by table dependency

Mark each expression with the tables it reads. Within each product, group factors connected by shared tables. Disjoint groups can be summed independently because every choice in one group pairs with every choice in the others. Consider four two-term sums on disjoint pairs of tables, each sum squared. Even when the factors alternate, the planner processes four term pairs per square. Full distribution would give 256 terms.

At each multiplication, retain shared tables until both sides have supplied their factors. Distribute only the remaining terms. Within a table, multiply values from the same physical row before summing. Cache these sums by table and sorted factor identifiers for this call. Addition and subtraction repeat each operand for missing table choices. Entirely unused tables multiply the final answer by their sizes.

Interlocking dependencies can still require many distinct products and repeated table scans. Planning and dictionary operations can dominate small inputs. No combination rows are stored.
