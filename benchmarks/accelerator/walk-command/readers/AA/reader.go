// Package parser reads a bounded JSON workflow from an immutable byte slice.
package parser

import "bytes"

const (
	maxSize        = 16 << 20
	maxItems       = 200_000
	maxTicks int64 = 1_000_000_000_000_000
	invalid  int64 = 1 << 62
)

type cursor struct {
	buf []byte
	at  int
}

func skip(data []byte, i int) int {
	for i < len(data) {
		switch data[i] {
		case ' ', '\n', '\r', '\t':
			i++
		default:
			return i
		}
	}
	return i
}

func (r *cursor) take(token byte) bool {
	i := r.at
	if i < len(r.buf) && r.buf[i] <= ' ' {
		i = skip(r.buf, i)
	}
	if i == len(r.buf) || r.buf[i] != token {
		return false
	}
	r.at = i + 1
	return true
}

// number consumes both an integer and its mandatory following delimiter.
// A failure returns a sentinel outside every permitted numeric range.
func (r *cursor) number(width int, delimiter byte) int64 {
	data, i := r.buf, r.at
	if i < len(data) && data[i] <= ' ' {
		i = skip(data, i)
	}
	if i == len(data) {
		return invalid
	}
	neg := data[i] == '-'
	if neg {
		i++
		if i == len(data) {
			return invalid
		}
	}
	d := data[i] - '0'
	if d > 9 {
		return invalid
	}
	value := int64(d)
	i++
	if i == len(data) {
		return invalid
	}
	// A compact one-digit field needs no width calculation or digit loop.
	if data[i] == delimiter {
		r.at = i + 1
		if neg {
			return -value
		}
		return value
	}
	// Zero must be followed immediately by whitespace or the delimiter.
	// All other magnitudes have at most 6, 7 or 16 decimal digits.
	if d != 0 {
		end := min(i+width-1, len(data))
		if width == 16 {
			for i+4 <= end {
				a, b, c, e := data[i]-'0', data[i+1]-'0', data[i+2]-'0', data[i+3]-'0'
				if a > 9 || b > 9 || c > 9 || e > 9 {
					break
				}
				value = value*10000 + int64(a)*1000 + int64(b)*100 + int64(c)*10 + int64(e)
				i += 4
			}
		}
		for i < end {
			digit := data[i] - '0'
			if digit > 9 {
				break
			}
			value = value*10 + int64(digit)
			i++
		}
	}
	if i < len(data) && data[i] <= ' ' {
		i = skip(data, i)
	}
	if i == len(data) || data[i] != delimiter {
		return invalid
	}
	r.at = i + 1
	if neg {
		return -value
	}
	return value
}

// Read accepts exactly [successors,costs,queries] within the workflow limits.
func Read(data []byte) ([]int, []int64, [][2]int64, bool) {
	if len(data) < 12 || len(data) > maxSize {
		return nil, nil, nil, false
	}
	r := cursor{buf: data}
	if !r.take('[') || !r.take('[') {
		return nil, nil, nil, false
	}

	// Count only the first flat list. Its length is also the exclusive
	// index bound, so successors can be checked on their first read.
	rest := data[r.at:]
	closeAt := bytes.IndexByte(rest, ']')
	if closeAt < 1 {
		return nil, nil, nil, false
	}
	n := bytes.Count(rest[:closeAt], []byte{','}) + 1
	if n > maxItems || closeAt < 2*n-1 || len(rest)-closeAt < 2*n+7 {
		return nil, nil, nil, false
	}
	next := make([]int, n)
	for i := range next {
		delimiter := byte(',')
		if i+1 == n {
			delimiter = ']'
		}
		x := r.number(6, delimiter)
		if x < 0 || x >= int64(n) {
			return nil, nil, nil, false
		}
		next[i] = int(x)
	}
	if !r.take(',') || !r.take('[') {
		return nil, nil, nil, false
	}
	cost := make([]int64, n)
	for i := range cost {
		delimiter := byte(',')
		if i+1 == n {
			delimiter = ']'
		}
		c := r.number(7, delimiter)
		if c < -1_000_000 || c > 1_000_000 {
			return nil, nil, nil, false
		}
		cost[i] = c
	}
	if !r.take(',') || !r.take('[') {
		return nil, nil, nil, false
	}
	r.at = skip(data, r.at)
	if r.at == len(data) {
		return nil, nil, nil, false
	}
	count := 0
	if data[r.at] != ']' {
		if data[r.at] != '[' {
			return nil, nil, nil, false
		}
		// Each pair contains one comma and adjacent pairs share one.
		commas := bytes.Count(data[r.at:], []byte{','})
		if commas%2 == 0 || commas > 2*maxItems-1 {
			return nil, nil, nil, false
		}
		count = (commas + 1) / 2
		if len(data)-r.at < 6*count+1 {
			return nil, nil, nil, false
		}
	}
	requests := make([][2]int64, count)
	for i := range requests {
		if i != 0 && r.at+1 < len(data) && data[r.at] == ',' && data[r.at+1] == '[' {
			r.at += 2
		} else if (i != 0 && !r.take(',')) || !r.take('[') {
			return nil, nil, nil, false
		}
		start := r.number(6, ',')
		if start < 0 || start >= int64(n) {
			return nil, nil, nil, false
		}
		ticks := r.number(16, ']')
		if ticks < 0 || ticks > maxTicks {
			return nil, nil, nil, false
		}
		requests[i] = [2]int64{start, ticks}
	}
	if !r.take(']') || !r.take(']') || skip(data, r.at) != len(data) {
		return nil, nil, nil, false
	}
	return next, cost, requests, true
}
