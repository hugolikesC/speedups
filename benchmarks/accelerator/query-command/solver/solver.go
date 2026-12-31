// Package solver computes exact sums with the selected arithmetic methods.
package solver

import (
	"math/big"
	full "speedups.local/query/engines/AM"
	"speedups.local/query/schema"
)

func Solve(rows [][]schema.Row, edges []schema.Edge, expr *schema.Expr) *big.Int {
	return full.Solve(rows, edges, expr)
}
