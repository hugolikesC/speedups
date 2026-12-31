// Package parser reads bounded tables of four signed integers per row.
package parser

import "bytes"

const (
	maxInput = 8 << 20
	maxRows  = 1 << 14
)

func spaces(data []byte, p int) int {
	for p < len(data) {
		switch data[p] {
		case ' ', '\n', '\r', '\t':
			p++
		default:
			return p
		}
	}
	return p
}

// take consumes one structural byte, propagating an earlier failure.
func take(data []byte, p int, token byte) int {
	if p < 0 || p >= len(data) {
		return -1
	}
	if data[p] == token {
		return p + 1
	}
	p = spaces(data, p)
	if p < len(data) && data[p] == token {
		return p + 1
	}
	return -1
}

func hexDigit(c byte) byte {
	if value := c - '0'; value < 10 {
		return value
	}
	if value := (c | 32) - 'a'; value < 6 {
		return 10 + value
	}
	return 255
}

// p follows the opening quote. Only Unicode escapes can represent
// characters in an ASCII identifier. Compare them without a key buffer.
func matchName(data []byte, p int, name string) int {
	if len(name) >= len(data)-p {
		return -1
	}
	for i := 0; i < len(name); i++ {
		if p == len(data) {
			return -1
		}
		c := data[p]
		p++
		if c == '\\' {
			if len(data)-p < 5 || data[p] != 'u' || data[p+1] != '0' || data[p+2] != '0' {
				return -1
			}
			hi, lo := hexDigit(data[p+3]), hexDigit(data[p+4])
			if hi > 7 || lo > 15 {
				return -1
			}
			c = hi<<4 | lo
			p += 5
		}
		if c != name[i] {
			return -1
		}
	}
	if p < len(data) && data[p] == '"' {
		return p + 1
	}
	return -1
}

// row starts just after '[' and consumes its closing ']'.
func row(data []byte, p int, dst *[4]int64) int {
	if len(data)-p < 8 {
		return -1
	}
	// Compact rows of four one-digit fields need no cursor loop.
	s := data[p : p+8]
	if s[1] == ',' && s[3] == ',' && s[5] == ',' && s[7] == ']' {
		a, b, c, d := s[0]-'0', s[2]-'0', s[4]-'0', s[6]-'0'
		if a > 9 || b > 9 || c > 9 || d > 9 {
			return -1
		}
		*dst = [4]int64{int64(a), int64(b), int64(c), int64(d)}
		return p + 8
	}

	for column, sep := range [4]byte{',', ',', ',', ']'} {
		if p == len(data) {
			return -1
		}
		if data[p] <= ' ' {
			p = spaces(data, p)
			if p == len(data) {
				return -1
			}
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
		// A first zero already ends the number. Otherwise the magnitude
		// before each multiplication is at most one million.
		if first != 0 {
			for p < len(data) {
				digit := data[p] - '0'
				if digit > 9 {
					break
				}
				value = value*10 + int64(digit)
				if value > 1_000_000 {
					return -1
				}
				p++
			}
		}
		if negative {
			value = -value
		}
		dst[column] = value
		if p < len(data) && data[p] == sep {
			p++
		} else {
			p = take(data, p, sep)
			if p < 0 {
				return -1
			}
		}
	}
	return p
}

// table starts after the outer '['. A valid numeric table contains no
// quote, so when more keys follow, the next quote bounds the row count.
func table(data []byte, p int, last bool) ([][4]int64, int) {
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
	section := data[p:]
	if !last {
		end := bytes.IndexByte(section, '"')
		if end < 0 {
			return nil, -1
		}
		section = section[:end]
	}
	count := bytes.Count(section, []byte{'['})
	// Each row takes at least nine bytes plus a comma or table close.
	if count == 0 || count > maxRows || count > len(section)/10 {
		return nil, -1
	}
	rows := make([][4]int64, count)
	p++
	for i := range rows {
		if i != 0 {
			if len(data)-p >= 2 && data[p] == ',' && data[p+1] == '[' {
				p += 2
			} else {
				p = take(data, take(data, p, ','), '[')
				if p < 0 {
					return nil, -1
				}
			}
		}
		p = row(data, p, &rows[i])
		if p < 0 {
			return nil, -1
		}
	}
	return rows, take(data, p, ']')
}

// Read validates the complete object and returns tables in names order.
// The caller supplies one to five distinct, nonempty ASCII identifiers.
func Read(data []byte, names []string) ([][][4]int64, bool) {
	if len(data) > maxInput || len(names) == 0 || len(names) > 5 {
		return nil, false
	}
	p := take(data, 0, '{')
	if p < 0 {
		return nil, false
	}
	out := make([][][4]int64, len(names))
	for k := range names {
		if k != 0 {
			p = take(data, p, ',')
		}
		p = take(data, p, '"')
		if p < 0 {
			return nil, false
		}
		slot := -1
		for j, name := range names {
			if out[j] == nil {
				if next := matchName(data, p, name); next >= 0 {
					slot, p = j, next
					break
				}
			}
		}
		if slot < 0 {
			return nil, false
		}
		p = take(data, take(data, p, ':'), '[')
		if p < 0 {
			return nil, false
		}
		out[slot], p = table(data, p, k+1 == len(names))
		if p < 0 {
			return nil, false
		}
	}
	p = take(data, p, '}')
	if p < 0 || spaces(data, p) != len(data) {
		return nil, false
	}
	return out, true
}
