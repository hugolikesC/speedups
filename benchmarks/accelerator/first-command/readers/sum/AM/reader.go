// Package parser reads named tables of four bounded integers per row.
package parser

import "bytes"

const (
	maxInput = 8 << 20
	maxRows  = 16384
	maxValue = 1000000
)

func spaces(data []byte, p int) int {
	for p < len(data) {
		switch data[p] {
		case ' ', '\t', '\r', '\n':
			p++
		default:
			return p
		}
	}
	return p
}

// take returns the next position or propagates a failed match.
func take(data []byte, p int, want byte) int {
	if p < 0 || p >= len(data) {
		return -1
	}
	if data[p] == want {
		return p + 1
	}
	p = spaces(data, p)
	if p < len(data) && data[p] == want {
		return p + 1
	}
	return -1
}

// For ASCII identifiers the only possible escaped spelling of a
// character is a Unicode escape with two leading zeroes.
func keyEnd(data []byte, p int, name string) int {
	if len(data)-p <= len(name) {
		return -1
	}
	for j := 0; j < len(name); j++ {
		if p >= len(data) {
			return -1
		}
		c := name[j]
		if data[p] == c {
			p++
			continue
		}
		if len(data)-p < 6 || data[p] != '\\' || data[p+1] != 'u' ||
			data[p+2] != '0' || data[p+3] != '0' || data[p+4] != '0'+(c>>4) {
			return -1
		}
		low := c & 15
		if data[p+5] != "0123456789abcdef"[low] && data[p+5] != "0123456789ABCDEF"[low] {
			return -1
		}
		p += 6
	}
	if p < len(data) && data[p] == '"' {
		return p + 1
	}
	return -1
}

func row(data []byte, p int, dst *[4]int64) int {
	p = take(data, p, '[')
	if p < 0 {
		return -1
	}
	for column := 0; column < 4; column++ {
		p = spaces(data, p)
		if p >= len(data) {
			return -1
		}
		negative := data[p] == '-'
		if negative {
			p++
			if p == len(data) {
				return -1
			}
		}
		first := data[p] - '0'
		if first > 9 {
			return -1
		}
		value := int64(first)
		p++

		// A nonzero token has at most six further digits. Any extra
		// digit, including one after a lone zero, fails the separator.
		if first != 0 {
			for _, c := range data[p:min(p+6, len(data))] {
				digit := c - '0'
				if digit > 9 {
					break
				}
				value = value*10 + int64(digit)
				p++
			}
			if value > maxValue {
				return -1
			}
		}
		if negative {
			value = -value
		}
		dst[column] = value
		separator := ",,,]"[column]
		if p < len(data) && data[p] == separator {
			p++
		} else {
			p = take(data, p, separator)
			if p < 0 {
				return -1
			}
		}
	}
	return p
}

func table(data []byte, p int, more bool) ([][4]int64, int) {
	p = take(data, p, '[')
	if p < 0 {
		return nil, -1
	}
	p = spaces(data, p)
	if p == len(data) {
		return nil, -1
	}
	if data[p] == ']' {
		return [][4]int64{}, p + 1
	}
	if data[p] != '[' {
		return nil, -1
	}

	// A valid table contains no quotes. Count row openings before
	// the next key, then validate each row and delimiter independently.
	body := data[p:]
	if more {
		stop := bytes.IndexByte(body, '"')
		if stop < 0 {
			return nil, -1
		}
		body = body[:stop]
	}
	n := bytes.Count(body, []byte{'['})
	// At least nine bytes per row and one comma or closing bracket.
	if n > maxRows || n > len(body)/10 {
		return nil, -1
	}
	rows := make([][4]int64, n)
	for j := range rows {
		if j > 0 {
			p = take(data, p, ',')
		}
		p = row(data, p, &rows[j])
		if p < 0 {
			return nil, -1
		}
	}
	return rows, take(data, p, ']')
}

// Read expects one to five distinct ASCII identifiers. A nil result
// slot denotes a name not yet seen, including when other tables are empty.
func Read(data []byte, names []string) ([][][4]int64, bool) {
	if len(data) > maxInput || len(names) == 0 || len(names) > 5 {
		return nil, false
	}
	p := take(data, 0, '{')
	if p < 0 {
		return nil, false
	}
	result := make([][][4]int64, len(names))
	for i := range names {
		if i > 0 {
			p = take(data, p, ',')
		}
		p = take(data, p, '"')
		if p < 0 {
			return nil, false
		}
		slot := -1
		for j, name := range names {
			if result[j] != nil {
				continue
			}
			if end := keyEnd(data, p, name); end >= 0 {
				slot, p = j, end
				break
			}
		}
		if slot < 0 {
			return nil, false
		}
		p = take(data, p, ':')
		result[slot], p = table(data, p, i+1 < len(names))
		if p < 0 {
			return nil, false
		}
	}
	p = take(data, p, '}')
	if p < 0 || spaces(data, p) != len(data) {
		return nil, false
	}
	return result, true
}
