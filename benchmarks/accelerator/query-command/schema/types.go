// Package schema defines an exact query over integer rows.
package schema

type Row [4]int64

// Edge joins a field in the parent to one in the current child.
// The operator "*" means an independent choice with no condition.
type Edge struct {
	Parent int
	Left   int
	Op     string
	Right  int
}

type Expr struct {
	Op    string
	Value int64
	Table int
	Field int
	L     *Expr
	R     *Expr
}

type Query struct {
	Names   []string
	Edges   []Edge
	Formula *Expr
}
