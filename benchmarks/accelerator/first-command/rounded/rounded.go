// Package rounded sums a cubic weight in an index and one rounded line.
package rounded

import (
	"errors"
	"math/big"
)

const (
	MaxBytes  = 65536
	bound     = int64(1_000_000_000_000_000)
	maxWeight = 1_000_000
)

var errInvalid = errors.New("expected [n,a,b,d,[c0,...,c9]] with bounded integer fields and a positive divisor")

// Calculate evaluates y=floor((a*x+b)/d) over x in [0,n). The weights
// are in the order 1,x,y,x²,xy,y²,x³,x²y,xy²,y³. It owns no shared state.
func Calculate(n, a, b, d int64, weights [10]int64) (*big.Int, error) {
	if n < 0 || n > bound || a < -bound || a > bound || b < -bound || b > bound || d < 1 || d > bound {
		return nil, errInvalid
	}
	for _, v := range weights {
		if v < -maxWeight || v > maxWeight {
			return nil, errInvalid
		}
	}
	return exact(n, a, b, d, weights), nil
}

type reader struct {
	data []byte
	pos  int
}

func (p *reader) skip() {
	for p.pos < len(p.data) {
		switch p.data[p.pos] {
		case ' ', '\t', '\r', '\n':
			p.pos++
		default:
			return
		}
	}
}

func (p *reader) take(token byte) bool {
	p.skip()
	if p.pos == len(p.data) || p.data[p.pos] != token {
		return false
	}
	p.pos++
	return true
}

func (p *reader) number() (int64, bool) {
	p.skip()
	neg := p.pos < len(p.data) && p.data[p.pos] == '-'
	if neg {
		p.pos++
	}
	if p.pos == len(p.data) {
		return 0, false
	}
	if p.data[p.pos] == '0' {
		p.pos++
		return 0, true
	}
	start := p.pos
	var v int64
	for p.pos < len(p.data) {
		digit := p.data[p.pos] - '0'
		if digit > 9 {
			break
		}
		// At loop entry v <= 10^15, so even the first rejected value fits.
		v = v*10 + int64(digit)
		if v > bound {
			return 0, false
		}
		p.pos++
	}
	if neg {
		v = -v
	}
	return v, p.pos > start
}

// Sum checks one complete JSON request and returns an independent integer.
// The reader accepts only plain JSON integers, arrays and JSON whitespace.
func Sum(data []byte) (*big.Int, error) {
	if len(data) > MaxBytes {
		return nil, errInvalid
	}
	p := reader{data: data}
	if !p.take('[') {
		return nil, errInvalid
	}
	var line [4]int64
	var weights [10]int64
	for i := range line {
		v, ok := p.number()
		if !ok || !p.take(',') {
			return nil, errInvalid
		}
		line[i] = v
	}
	if !p.take('[') {
		return nil, errInvalid
	}
	for i := range weights {
		if i > 0 && !p.take(',') {
			return nil, errInvalid
		}
		v, ok := p.number()
		if !ok {
			return nil, errInvalid
		}
		weights[i] = v
	}
	if !p.take(']') || !p.take(']') {
		return nil, errInvalid
	}
	p.skip()
	if p.pos != len(data) {
		return nil, errInvalid
	}
	return Calculate(line[0], line[1], line[2], line[3], weights)
}
