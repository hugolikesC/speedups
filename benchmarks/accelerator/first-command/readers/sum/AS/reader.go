// Package parser reads a bounded object of four-integer tables.
package parser

import "bytes"

type cursor struct {
	buf []byte
}

func skipSpace(b []byte) []byte {
	for len(b) != 0 {
		switch b[0] {
		case ' ', '\t', '\n', '\r':
			b = b[1:]
		default:
			return b
		}
	}
	return b
}

func (p *cursor) take(want byte) bool {
	b := p.buf
	if len(b) != 0 && b[0] <= ' ' {
		b = skipSpace(b)
	}
	if len(b) == 0 || b[0] != want {
		return false
	}
	p.buf = b[1:]
	return true
}

func hexDigit(c byte) int {
	if c-'0' <= 9 {
		return int(c - '0')
	}
	c |= 0x20
	if c-'a' <= 5 {
		return int(c-'a') + 10
	}
	return -1
}

// An ASCII identifier cannot contain a quote, slash, backslash or control
// character. Only a Unicode escape can encode one of its bytes.
func escapedName(raw []byte, name string) bool {
	if len(raw) <= len(name) || (len(raw)-len(name))%5 != 0 {
		return false
	}
	for i := 0; i < len(name); i++ {
		if len(raw) == 0 {
			return false
		}
		if raw[0] != '\\' {
			if raw[0] != name[i] {
				return false
			}
			raw = raw[1:]
			continue
		}
		if len(raw) < 6 || string(raw[:4]) != "\\u00" {
			return false
		}
		hi, lo := hexDigit(raw[4]), hexDigit(raw[5])
		if hi < 0 || lo < 0 || hi*16+lo != int(name[i]) {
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
	// An escaped quote would leave a trailing backslash, which cannot match.
	end := bytes.IndexByte(p.buf, '"')
	if end <= 0 {
		return -1
	}
	raw := p.buf[:end]
	p.buf = p.buf[end+1:]
	for i, name := range names {
		if string(raw) == name {
			return i
		}
	}
	if bytes.IndexByte(raw, '\\') >= 0 {
		for i, name := range names {
			if escapedName(raw, name) {
				return i
			}
		}
	}
	return -1
}

// At most seven digits fit the domain. Requiring the delimiter next rejects
// remaining digits, including leading zeroes, before any overflow is possible.
func (p *cursor) number(delimiter byte) (int64, bool) {
	b := skipSpace(p.buf)
	negative := len(b) != 0 && b[0] == '-'
	if negative {
		b = b[1:]
	}
	if len(b) == 0 || b[0]-'0' > 9 {
		return 0, false
	}
	value, i := int(b[0]-'0'), 1
	if value != 0 {
		for end := min(7, len(b)); i < end; i++ {
			digit := b[i] - '0'
			if digit > 9 {
				break
			}
			value = 10*value + int(digit)
		}
	}
	if value > 1000000 {
		return 0, false
	}
	p.buf = b[i:]
	if !p.take(delimiter) {
		return 0, false
	}
	if negative {
		value = -value
	}
	return int64(value), true
}

func (p *cursor) row(dest *[4]int64) bool {
	if !p.take('[') {
		return false
	}
	for i := range dest {
		end := byte(',')
		if i == 3 {
			end = ']'
		}
		v, ok := p.number(end)
		if !ok {
			return false
		}
		dest[i] = v
	}
	return true
}

func (p *cursor) table() [][4]int64 {
	if !p.take('[') {
		return nil
	}
	if p.take(']') {
		return [][4]int64{}
	}
	var first [4]int64
	if !p.row(&first) {
		return nil
	}
	if p.take(']') {
		return [][4]int64{first}
	}
	if !p.take(',') {
		return nil
	}

	// A valid numeric table contains no quotes. Before the next key each
	// remaining row needs one '[' and at least ten bytes with its delimiter.
	span := p.buf
	if i := bytes.IndexByte(span, '"'); i >= 0 {
		span = span[:i]
	}
	more := bytes.Count(span, []byte{'['})
	if more == 0 || more >= 16384 || len(span) < 10*more {
		return nil
	}
	rows := make([][4]int64, 1+more)
	rows[0] = first
	for i := 1; i < len(rows); i++ {
		if i > 1 && !p.take(',') {
			return nil
		}
		if !p.row(&rows[i]) {
			return nil
		}
	}
	if !p.take(']') {
		return nil
	}
	return rows
}

// Read returns tables in the order of the distinct ASCII identifiers in names.
func Read(data []byte, names []string) ([][][4]int64, bool) {
	if len(data) < 8 || len(data) > 8<<20 || len(names) < 1 || len(names) > 5 {
		return nil, false
	}
	p := cursor{data}
	if !p.take('{') {
		return nil, false
	}
	result := make([][][4]int64, len(names))
	for i := range names {
		if i != 0 && !p.take(',') {
			return nil, false
		}
		index := p.key(names)
		if index < 0 || result[index] != nil || !p.take(':') {
			return nil, false
		}
		result[index] = p.table()
		if result[index] == nil {
			return nil, false
		}
	}
	if !p.take('}') || len(skipSpace(p.buf)) != 0 {
		return nil, false
	}
	return result, true
}
