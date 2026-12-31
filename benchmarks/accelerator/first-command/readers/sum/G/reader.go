package parser

import "bytes"

type scannerG struct {
	data []byte
	pos  int
}

type tableG struct {
	start, end, rows int
}

// An actual zero byte is distinct from the end marker.
func (s *scannerG) token() int {
	for s.pos < len(s.data) {
		c := s.data[s.pos]
		s.pos++
		if c > ' ' || (c != ' ' && c != '\t' && c != '\n' && c != '\r') {
			return int(c)
		}
	}
	return -1
}

func hexG(c byte) byte {
	if c >= '0' && c <= '9' {
		return c - '0'
	}
	c |= 32
	if c >= 'a' && c <= 'f' {
		return c - 'a' + 10
	}
	return 255
}

// Decode the bytes following a backslash. No non-ASCII code point can
// identify one of the expected names, including a paired surrogate.
func escapeG(d []byte) (byte, int) {
	if len(d) == 0 {
		return 0, 0
	}
	switch d[0] {
	case '"', '\\', '/':
		return d[0], 1
	case 'b':
		return '\b', 1
	case 'f':
		return '\f', 1
	case 'n':
		return '\n', 1
	case 'r':
		return '\r', 1
	case 't':
		return '\t', 1
	case 'u':
		if len(d) < 5 || d[1] != '0' || d[2] != '0' {
			return 0, 0
		}
		hi, lo := hexG(d[3]), hexG(d[4])
		if hi <= 7 && lo <= 15 {
			return hi<<4 | lo, 5
		}
	}
	return 0, 0
}

// Match the decoded name and its closing quote directly against one
// expected identifier. At most five names need to be tried per key.
func matchG(d []byte, name string) int {
	if len(d) <= len(name) {
		return 0
	}
	i := 0
	for j := 0; j < len(name); j++ {
		if i >= len(d) {
			return 0
		}
		c := d[i]
		i++
		if c == '\\' {
			decoded, width := escapeG(d[i:])
			if width == 0 {
				return 0
			}
			c = decoded
			i += width
		} else if c == '"' || c < ' ' || c >= 128 {
			return 0
		}
		if c != name[j] {
			return 0
		}
	}
	if i < len(d) && d[i] == '"' {
		return i + 1
	}
	return 0
}

// The outer bracket of the table has already been consumed. Find row
// terminators and separators first. Each row needs at least seven bytes
// between its brackets, even when every value is a single digit.
func (s *scannerG) measure() (tableG, bool) {
	open := s.token()
	if open == ']' {
		return tableG{}, true
	}
	if open != '[' {
		return tableG{}, false
	}
	spec := tableG{start: s.pos}
	for spec.rows < 16384 {
		width := bytes.IndexByte(s.data[s.pos:], ']')
		if width < 7 {
			return tableG{}, false
		}
		spec.rows++
		s.pos += width + 1
		if s.pos+1 < len(s.data) && s.data[s.pos] == ',' && s.data[s.pos+1] == '[' {
			s.pos += 2
			continue
		}
		spec.end = s.pos
		sep := s.token()
		if sep == ']' {
			return spec, true
		}
		if sep != ',' || s.token() != '[' {
			return tableG{}, false
		}
	}
	return tableG{}, false
}

// The measured slice begins immediately after the first row opener and
// ends immediately after the last row terminator. Verify every field.
func fillG(data []byte, rows [][4]int64) bool {
	s := scannerG{data: data}
	for i := range rows {
		if i != 0 && (s.token() != ',' || s.token() != '[') {
			return false
		}
		for j := 0; j < 4; j++ {
			c := s.token()
			neg := c == '-'
			if neg {
				if s.pos == len(data) {
					return false
				}
				c = int(data[s.pos])
				s.pos++
			}
			if uint(c-'0') > 9 {
				return false
			}
			v := int64(c - '0')
			if v != 0 {
				// At most seven digits fit. Extra digits, including ones
				// after a leading zero, fail the delimiter check below.
				p := s.pos
				stop := min(len(data), p+6)
				for p < stop {
					d := data[p] - '0'
					if d > 9 {
						break
					}
					v = 10*v + int64(d)
					p++
				}
				if v > 1_000_000 {
					return false
				}
				s.pos = p
				if neg {
					v = -v
				}
			}
			if s.token() != int(",,,]"[j]) {
				return false
			}
			rows[i][j] = v
		}
	}
	return s.pos == len(data)
}

// Read validates a bounded set of four-column integer tables and returns
// them in the order requested by names.
func Read(data []byte, names []string) ([][][4]int64, bool) {
	if len(data) > 8<<20 || len(names) < 1 || len(names) > 5 {
		return nil, false
	}
	s := scannerG{data: data}
	if s.token() != '{' {
		return nil, false
	}
	var spans [5]tableG
	seen, total := 0, 0
	for field := range names {
		if field != 0 && s.token() != ',' {
			return nil, false
		}
		if s.token() != '"' {
			return nil, false
		}
		index := -1
		for i, name := range names {
			if used := matchG(data[s.pos:], name); used != 0 {
				s.pos += used
				index = i
				break
			}
		}
		if index < 0 || seen&(1<<index) != 0 {
			return nil, false
		}
		seen |= 1 << index
		if s.token() != ':' || s.token() != '[' {
			return nil, false
		}
		spec, ok := s.measure()
		if !ok {
			return nil, false
		}
		spans[index] = spec
		total += spec.rows
	}
	if s.token() != '}' || s.token() != -1 {
		return nil, false
	}

	out := make([][][4]int64, len(names))
	storage := make([][4]int64, total)
	offset := 0
	for i := range out {
		spec := spans[i]
		end := offset + spec.rows
		out[i] = storage[offset:end:end]
		if spec.rows != 0 && !fillG(data[spec.start:spec.end], out[i]) {
			return nil, false
		}
		offset = end
	}
	return out, true
}
