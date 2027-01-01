// Package region computes a total over a constrained grid or two rounded schedules.
package region

import (
	"encoding/json"
	"errors"
	"math/big"
	"speedups.local/first/edge"
)

const limit int64 = 1_000_000_000_000_000

var (
	maxBound = new(big.Int).Mul(big.NewInt(limit), big.NewInt(limit))
	badGrid  = errors.New("expected [width,height,[[u,v,w],...],[ten weights]] within the grid limits")
	badPair  = errors.New("expected [n,[a,b,d],comparison,[p,q,r],[ten yes weights],[ten no weights]] within the schedule limits")
)

type Quartic func(int64, int64, *big.Int, int64, [15]*big.Int) *big.Int

// Line represents floor((A*x+B)/D), with D strictly positive.
type Line struct{ A, B, D int64 }

// Rule represents U*x+V*y <= W. The caller retains ownership of W.
type Rule struct {
	U, V int64
	W    *big.Int
}

func bounded(x int64) bool   { return x >= -limit && x <= limit }
func dimension(x int64) bool { return x >= 0 && x <= limit }
func (l Line) valid() bool   { return bounded(l.A) && bounded(l.B) && l.D > 0 && l.D <= limit }
func weights(c [10]int64) bool {
	for _, x := range c {
		if x < -1_000_000 || x > 1_000_000 {
			return false
		}
	}
	return true
}
func relation(s string) bool {
	switch s {
	case "<", "<=", "==", "!=", ">=", ">":
		return true
	}
	return false
}

// Grid adds the cubic at integer points in [0,width) × [0,height) satisfying all rules.
func Grid(width, height int64, rules []Rule, c [10]int64) (*big.Int, error) {
	if !dimension(width) || !dimension(height) || len(rules) > 48 || !weights(c) {
		return nil, badGrid
	}
	for _, r := range rules {
		if !bounded(r.U) || !bounded(r.V) || r.W == nil || r.W.CmpAbs(maxBound) > 0 {
			return nil, badGrid
		}
	}
	return gridBY(width, height, rules, c, edge.Sum), nil
}

// Paired adds the selected cubic in (x,left(x)) for 0 <= x < n.
func Paired(n int64, left Line, op string, right Line, yes, no [10]int64) (*big.Int, error) {
	if !dimension(n) || !left.valid() || !right.valid() || !relation(op) || !weights(yes) || !weights(no) {
		return nil, badPair
	}
	return pairedBT(n, left, op, right, yes, no, edge.Sum), nil
}

// JSON syntax is checked separately. This cursor restricts each number to a
// decimal integer and limits storage even on an excessively long input.
type cursor struct{ b []byte }

func (p *cursor) skip() {
	for len(p.b) > 0 {
		switch p.b[0] {
		case ' ', '\r', '\n', '\t':
			p.b = p.b[1:]
		default:
			return
		}
	}
}
func (p *cursor) take(c byte) bool {
	p.skip()
	if len(p.b) == 0 || p.b[0] != c {
		return false
	}
	p.b = p.b[1:]
	return true
}
func (p *cursor) done() bool { p.skip(); return len(p.b) == 0 }

func (p *cursor) integer(ptr *int64) bool {
	neg := p.take('-')
	k := 0
	var x int64
	for k < len(p.b) && p.b[k] >= '0' && p.b[k] <= '9' {
		x = x*10 + int64(p.b[k]-'0')
		if x > limit {
			return false
		}
		k++
	}
	if k == 0 {
		return false
	}
	p.b = p.b[k:]
	if neg {
		x = -x
	}
	*ptr = x
	return true
}

func (p *cursor) bound(v **big.Int) bool {
	p.skip()
	k := 0
	if len(p.b) > 0 && p.b[0] == '-' {
		k++
	}
	start := k
	for k < len(p.b) && p.b[k] >= '0' && p.b[k] <= '9' {
		k++
		if k-start > 31 {
			return false
		}
	}
	if k == start {
		return false
	}
	z, ok := new(big.Int).SetString(string(p.b[:k]), 10)
	if !ok {
		return false
	}
	*v = z
	p.b = p.b[k:]
	return true
}

func (p *cursor) coeff(c *[10]int64) bool {
	if !p.take('[') {
		return false
	}
	for i := range c {
		if (i > 0 && !p.take(',')) || !p.integer(&c[i]) {
			return false
		}
	}
	return p.take(']')
}
func (p *cursor) line(l *Line) bool {
	return p.take('[') && p.integer(&l.A) && p.take(',') && p.integer(&l.B) && p.take(',') && p.integer(&l.D) && p.take(']')
}

func (p *cursor) op(s *string) bool {
	p.skip()
	if len(p.b) < 3 || p.b[0] != '"' {
		return false
	}
	// Two comparison characters need at most twelve bytes in JSON escapes.
	for k := 1; k < len(p.b) && k <= 13; k++ {
		if p.b[k] != '"' {
			continue
		}
		if json.Unmarshal(p.b[:k+1], s) != nil || !relation(*s) {
			return false
		}
		p.b = p.b[k+1:]
		return true
	}
	return false
}

// GridJSON reads one complete grid request, including every inequality.
func GridJSON(b []byte) (*big.Int, error) {
	if !json.Valid(b) {
		return nil, badGrid
	}
	p := cursor{b}
	var w, h int64
	var c [10]int64
	if !p.take('[') || !p.integer(&w) || !p.take(',') || !p.integer(&h) || !p.take(',') || !p.take('[') {
		return nil, badGrid
	}
	var storage [48]Rule
	used := 0
	if !p.take(']') {
		for {
			if used == len(storage) {
				return nil, badGrid
			}
			r := &storage[used]
			if !p.take('[') || !p.integer(&r.U) || !p.take(',') || !p.integer(&r.V) || !p.take(',') || !p.bound(&r.W) || !p.take(']') {
				return nil, badGrid
			}
			used++
			if p.take(']') {
				break
			}
			if !p.take(',') {
				return nil, badGrid
			}
		}
	}
	if !p.take(',') || !p.coeff(&c) || !p.take(']') || !p.done() {
		return nil, badGrid
	}
	return Grid(w, h, storage[:used], c)
}

// PairedJSON reads both rounded lines, a comparison and both charges.
func PairedJSON(b []byte) (*big.Int, error) {
	if !json.Valid(b) {
		return nil, badPair
	}
	p := cursor{b}
	var n int64
	var left, right Line
	var op string
	var yes, no [10]int64
	if !p.take('[') || !p.integer(&n) || !p.take(',') || !p.line(&left) || !p.take(',') || !p.op(&op) || !p.take(',') || !p.line(&right) || !p.take(',') || !p.coeff(&yes) || !p.take(',') || !p.coeff(&no) || !p.take(']') || !p.done() {
		return nil, badPair
	}
	return Paired(n, left, op, right, yes, no)
}
