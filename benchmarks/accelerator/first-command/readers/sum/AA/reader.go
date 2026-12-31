// Package parser reads a bounded object of four-column integer tables.
package parser

import "bytes"

type cursor struct {
	rest []byte
}

func skipJSONSpace(s []byte) []byte {
	for len(s) > 0 {
		switch s[0] {
		case ' ', '\n', '\r', '\t':
			s = s[1:]
		default:
			return s
		}
	}
	return s
}

func (p *cursor) take(want byte) bool {
	s := skipJSONSpace(p.rest)
	if len(s) == 0 || s[0] != want {
		return false
	}
	p.rest = s[1:]
	return true
}

// An ASCII identifier contains no quote, slash, backslash or control byte.
// Only a six-byte Unicode escape can encode one of its characters indirectly.
func keyEquals(raw []byte, name string) bool {
	if len(raw) == len(name) {
		return string(raw) == name
	}
	if len(raw) < len(name) || (len(raw)-len(name))%5 != 0 {
		return false
	}
	const lower = "0123456789abcdef"
	const upper = "0123456789ABCDEF"
	for i := 0; i < len(name); i++ {
		if len(raw) == 0 {
			return false
		}
		want := name[i]
		if raw[0] == want {
			raw = raw[1:]
			continue
		}
		lo := want & 15
		if len(raw) < 6 || raw[0] != '\\' || raw[1] != 'u' || raw[2] != '0' || raw[3] != '0' ||
			raw[4] != '0'+(want>>4) || (raw[5] != lower[lo] && raw[5] != upper[lo]) {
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
	// An escaped quote cannot belong to any of the promised identifiers.
	end := bytes.IndexByte(p.rest, '"')
	if end < 1 {
		return -1
	}
	raw := p.rest[:end]
	p.rest = p.rest[end+1:]
	for i, name := range names {
		if keyEquals(raw, name) {
			return i
		}
	}
	return -1
}

// field ends in a comma for the first three columns and a bracket for the last.
func (p *cursor) field(end byte) (int64, bool) {
	s := skipJSONSpace(p.rest)
	if len(s) < 2 {
		return 0, false
	}
	negative := s[0] == '-'
	if negative {
		s = s[1:]
	}
	first := s[0] - '0'
	if first > 9 {
		return 0, false
	}
	v := int64(first)
	s = s[1:]
	if first != 0 {
		for len(s) > 0 {
			digit := s[0] - '0'
			if digit > 9 {
				break
			}
			// At most 100000 * 10 + 9 can enter the accumulator.
			if v > 100000 {
				return 0, false
			}
			v = v*10 + int64(digit)
			s = s[1:]
		}
		if v > 1_000_000 {
			return 0, false
		}
		if negative {
			v = -v
		}
	}
	// After a zero the next non-space byte must already be the delimiter.
	s = skipJSONSpace(s)
	if len(s) == 0 || s[0] != end {
		return 0, false
	}
	p.rest = s[1:]
	return v, true
}

func (p *cursor) table() ([][4]int64, bool) {
	s := skipJSONSpace(p.rest)
	if len(s) == 0 {
		return nil, false
	}
	if s[0] == ']' {
		p.rest = s[1:]
		return [][4]int64{}, true
	}
	if s[0] != '[' {
		return nil, false
	}

	// No legal value contains a quote. Until the next key each '[' starts
	// one row, which needs at least nine bytes plus a comma or closing ']'.
	span := s
	if end := bytes.IndexByte(s, '"'); end >= 0 {
		span = s[:end]
	}
	n := bytes.Count(span, []byte{'['})
	if n > 16384 || len(span) < 10*n {
		return nil, false
	}

	rows := make([][4]int64, n)
	p.rest = s
	for row := range rows {
		if (row > 0 && !p.take(',')) || !p.take('[') {
			return nil, false
		}
		for col := range rows[row] {
			value, ok := p.field(",,,]"[col])
			if !ok {
				return nil, false
			}
			rows[row][col] = value
		}
	}
	if !p.take(']') {
		return nil, false
	}
	return rows, true
}

// Read matches each member to its requested slot, independently of file order.
func Read(data []byte, names []string) ([][][4]int64, bool) {
	if len(data) > 8<<20 || len(names) < 1 || len(names) > 5 {
		return nil, false
	}
	p := cursor{rest: data}
	if !p.take('{') {
		return nil, false
	}
	tables := make([][][4]int64, len(names))
	for member := range names {
		if member > 0 && !p.take(',') {
			return nil, false
		}
		index := p.key(names)
		if index < 0 || tables[index] != nil || !p.take(':') || !p.take('[') {
			return nil, false
		}
		rows, ok := p.table()
		if !ok {
			return nil, false
		}
		tables[index] = rows
	}
	if !p.take('}') || len(skipJSONSpace(p.rest)) != 0 {
		return nil, false
	}
	return tables, true
}
