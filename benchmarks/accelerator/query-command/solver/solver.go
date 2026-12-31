// Package solver uses checked arithmetic and an exact fallback.
package solver

import (
	"math/big"

	full "speedups.local/query/engines/AN"
	small "speedups.local/query/engines/BT"
	"speedups.local/query/schema"
)

func Solve(rows [][]schema.Row, edges []schema.Edge, expr *schema.Expr) *big.Int {
	if z, ok := small.Try(rows, edges, expr); ok {
		return big.NewInt(z)
	}
	return full.Solve(rows, edges, expr)
}
