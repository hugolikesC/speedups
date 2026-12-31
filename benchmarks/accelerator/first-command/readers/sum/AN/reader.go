// Package parser decodes named tables of bounded four-integer rows.
package parser

import "bytes"

const maxRows = 16384

type cursor struct {
	data []byte
	pos  int
}

func skip(data []byte, i int) int {
	for i < len(data) {
		switch data[i] {
		case ' ', '\t', '\r', '\n':
			i++
		default:
			return i
		}
	}
	return i
}

func (p *cursor) take(c byte) bool {
	if p.pos < len(p.data) && p.data[p.pos] <= ' ' {
		p.pos = skip(p.data, p.pos)
	}
	if p.pos == len(p.data) || p.data[p.pos] != c {
		return false
	}
	p.pos++
	return true
}

func nibble(b byte) byte {
	if '0' <= b && b <= '9' {
		return b - '0'
	}
	b |= 32
	if 'a' <= b && b <= 'f' {
		return b - 'a' + 10
	}
	return 255
}

// A JSON escape that produces an ASCII identifier character is necessarily
// a six-byte Unicode escape. Compare its digits without allocating a string.
func escapedName(raw []byte, name string) bool {
	for i := 0; i < len(name); i++ {
		if len(raw) == 0 {
			return false
		}
		if raw[0] == name[i] {
			raw = raw[1:]
			continue
		}
		if len(raw) < 6 || raw[0] != '\\' || raw[1] != 'u' || raw[2] != '0' || raw[3] != '0' ||
			nibble(raw[4]) != name[i]>>4 || nibble(raw[5]) != name[i]&15 {
			return false
		}
		raw = raw[6:]
	}
	return len(raw) == 0
}

func (p *cursor) key(names []string) int {
	if !p.take('"') {
		return -1
	}
	// An escaped quote cannot be part of an identifier. Its unfinished
	// backslash will also fail the exact comparison below.
	width := bytes.IndexByte(p.data[p.pos:], '"')
	if width < 1 {
		return -1
	}
	raw := p.data[p.pos : p.pos+width]
	p.pos += width + 1
	for i, name := range names {
		if len(name) == width && string(raw) == name {
			return i
		}
	}
	for i, name := range names {
		extra := width - len(name)
		if extra > 0 && extra%5 == 0 && escapedName(raw, name) {
			return i
		}
	}
	return -1
}

// The caller has consumed the row opening bracket. A zero consumes one
// digit. Other numbers consume at most seven. The delimiter check rejects
// extra digits before a long numeral could overflow the accumulator.
func (p *cursor) row(out *[4]int64) bool {
	b, i := p.data, p.pos
	for field := 0; field < 4; field++ {
		if i < len(b) && b[i] <= ' ' {
			i = skip(b, i)
		}
		if i == len(b) {
			return false
		}
		negative := b[i] == '-'
		if negative {
			i++
			if i == len(b) {
				return false
			}
		}
		digit := b[i] - '0'
		if digit > 9 {
			return false
		}
		v := int64(digit)
		i++
		if v != 0 {
			limit := min(i+6, len(b))
			for i < limit {
				digit = b[i] - '0'
				if digit > 9 {
					break
				}
				v = 10*v + int64(digit)
				i++
			}
			if v > 1000000 {
				return false
			}
		}
		if negative {
			v = -v
		}
		out[field] = v
		separator := byte(',')
		if field == 3 {
			separator = ']'
		}
		if i < len(b) && b[i] <= ' ' {
			i = skip(b, i)
		}
		if i == len(b) || b[i] != separator {
			return false
		}
		i++
	}
	p.pos = i
	return true
}

// table writes at most the smaller of one table limit and the free space.
func (p *cursor) table(free [][4]int64) int {
	if !p.take('[') {
		return -1
	}
	if p.take(']') {
		return 0
	}
	limit := min(maxRows, len(free))
	for i := 0; i < limit; i++ {
		if !p.take('[') || !p.row(&free[i]) {
			return -1
		}
		if p.take(',') {
			continue
		}
		if p.take(']') {
			return i + 1
		}
		return -1
	}
	return -1
}

// Read requires one to five distinct nonempty ASCII identifiers in names.
func Read(data []byte, names []string) ([][][4]int64, bool) {
	k := len(names)
	if k < 1 || k > 5 || len(data) > 8<<20 || len(data) < 7*k+1 {
		return nil, false
	}
	p := cursor{data: data}
	if !p.take('{') {
		return nil, false
	}

	// Valid keys have no opening brackets. Every table and every row
	// contributes one. The shortest first row costs nine bytes and every
	// later row costs at least ten including its preceding comma.
	count := bytes.Count(data, []byte{'['}) - k
	if count < 0 || count > k*maxRows || len(data) < 7*k+1+10*count-min(k, count) {
		return nil, false
	}
	storage := make([][4]int64, count)
	tables := make([][][4]int64, k)
	used := 0
	for member := 0; member < k; member++ {
		if member > 0 && !p.take(',') {
			return nil, false
		}
		index := p.key(names)
		if index < 0 || tables[index] != nil || !p.take(':') {
			return nil, false
		}
		size := p.table(storage[used:])
		if size < 0 {
			return nil, false
		}
		end := used + size
		tables[index] = storage[used:end:end]
		used = end
	}
	if used != count || !p.take('}') || skip(data, p.pos) != len(data) {
		return nil, false
	}
	return tables, true
}
