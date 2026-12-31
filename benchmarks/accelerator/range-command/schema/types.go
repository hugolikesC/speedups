// Package schema reads the integer polynomial language shared by the solvers.
package schema

type Expr struct {
	Op    string
	Value int64
	Index int
	L, R  *Expr
}
