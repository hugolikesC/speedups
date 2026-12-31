package schema

import (
	"encoding/json"
	"fmt"
	"io"
)

const MaxBytes = 8 << 20
const MaxRows = 16384

type stream struct {
	raw []byte
	i   int
}

func (s *stream) space() {
	for s.i < len(s.raw) {
		switch s.raw[s.i] {
		case ' ', '\n', '\r', '\t':
			s.i++
		default:
			return
		}
	}
}
func (s *stream) take(b byte) bool {
	s.space()
	if s.i == len(s.raw) || s.raw[s.i] != b {
		return false
	}
	s.i++
	return true
}
func (s *stream) name() (string, error) {
	if !s.take('"') {
		return "", fmt.Errorf("expected a table name at byte %d", s.i)
	}
	start := s.i - 1
	for s.i < len(s.raw) {
		b := s.raw[s.i]
		s.i++
		if b == '"' {
			var name string
			if err := json.Unmarshal(s.raw[start:s.i], &name); err != nil {
				return "", err
			}
			return name, nil
		}
		if b == '\\' && s.i < len(s.raw) {
			s.i++
		}
	}
	return "", fmt.Errorf("unfinished table name")
}

func (s *stream) value() (int64, error) {
	s.space()
	i := s.i
	neg := i < len(s.raw) && s.raw[i] == '-'
	if neg {
		i++
	}
	if i == len(s.raw) || !digit(s.raw[i]) {
		return 0, fmt.Errorf("expected an integer at byte %d", i)
	}
	leading := s.raw[i] == '0'
	var v int64
	for i < len(s.raw) && digit(s.raw[i]) {
		v = v*10 + int64(s.raw[i]-'0')
		if v > 1000000 {
			return 0, fmt.Errorf("value out of range at byte %d", s.i)
		}
		i++
		if leading {
			break
		}
	}
	s.i = i
	if neg {
		return -v, nil
	}
	return v, nil
}

func (s *stream) table() ([]Row, error) {
	if !s.take('[') {
		return nil, fmt.Errorf("expected table array at byte %d", s.i)
	}
	if s.take(']') {
		return []Row{}, nil
	}
	rows := make([]Row, 0, 32)
	for {
		if len(rows) == MaxRows {
			return nil, fmt.Errorf("table exceeds %d rows", MaxRows)
		}
		if !s.take('[') {
			return nil, fmt.Errorf("expected a row at byte %d", s.i)
		}
		var row Row
		for i := range row {
			if i != 0 && !s.take(',') {
				return nil, fmt.Errorf("expected four integers per row at byte %d", s.i)
			}
			x, err := s.value()
			if err != nil {
				return nil, err
			}
			row[i] = x
		}
		if !s.take(']') {
			return nil, fmt.Errorf("expected row end at byte %d", s.i)
		}
		rows = append(rows, row)
		if s.take(']') {
			return rows, nil
		}
		if !s.take(',') {
			return nil, fmt.Errorf("expected a comma at byte %d", s.i)
		}
	}
}

// Read requires one JSON object with each named table exactly once.
// Decode the fixed-width rows directly to avoid constructing generic JSON values.
func (q Query) Read(r io.Reader) ([][]Row, error) {
	raw, err := io.ReadAll(io.LimitReader(r, MaxBytes+1))
	if err != nil {
		return nil, err
	}
	if len(raw) > MaxBytes {
		return nil, fmt.Errorf("input exceeds %d bytes", MaxBytes)
	}
	s := stream{raw: raw}
	if !s.take('{') {
		return nil, fmt.Errorf("expected a JSON object")
	}
	indices := make(map[string]int, len(q.Names))
	for i, k := range q.Names {
		indices[k] = i
	}
	tables := make([][]Row, len(indices))
	for count := 0; count < len(tables); count++ {
		if count > 0 && !s.take(',') {
			return nil, fmt.Errorf("missing table or comma")
		}
		name, err := s.name()
		if err != nil {
			return nil, err
		}
		i, exists := indices[name]
		if !exists {
			return nil, fmt.Errorf("unknown or repeated table name")
		}
		delete(indices, name)
		if !s.take(':') {
			return nil, fmt.Errorf("expected delimiter after table name")
		}
		tables[i], err = s.table()
		if err != nil {
			return nil, fmt.Errorf("table %s: %w", name, err)
		}
	}
	if !s.take('}') {
		return nil, fmt.Errorf("expected object end after %d tables", len(tables))
	}
	s.space()
	if s.i != len(raw) {
		return nil, fmt.Errorf("trailing data at byte %d", s.i)
	}
	return tables, nil
}
