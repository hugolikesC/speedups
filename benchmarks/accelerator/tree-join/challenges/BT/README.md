# Three keys must agree on one row

Each case branches on all three key columns of a single table. In `pairwise_only`, every pair of tests accepts a different row. The full join is empty. In `rotated_fields`, reading the wrong child columns can select another complete row.

The other cases distinguish permutations with identical key sets, reuse an interior column in both directions and let descendants eliminate apparent matches. Repeated siblings multiply duplicate counts. Cancellation and zero weights preserve groups that a missing key removes. Signed endpoints accompany an odd total beyond exact consecutive integer precision in binary64.

The checks compare eight hand answers with exhaustive enumeration.
