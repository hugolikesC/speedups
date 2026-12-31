// Package solver totals nested integer ranges using the selected method.
package solver

import (
	"math/big"
	full "speedups.local/ranges/engines/AY"
	"speedups.local/ranges/schema"
)

func Solve(bounds [][]int64, tree *schema.Expr) *big.Int {
	return full.Solve(bounds, tree)
}
