package schema

import (
	"bytes"
	"encoding/json"
	"errors"
	"io"
)

const maxStop int64 = 1000000000000000

func alpha(x byte) bool { return 'a' <= x && x <= 'z' || 'A' <= x && x <= 'Z' }
func digit(x byte) bool { return '0' <= x && x <= '9' }
func name(s string) bool {
	if len(s) == 0 || !alpha(s[0]) {
		return false
	}
	for i := 1; i < len(s); i++ {
		if !alpha(s[i]) && !digit(s[i]) && s[i] != '_' {
			return false
		}
	}
	switch s {
	case "sum", "range", "False", "None", "True", "and", "as", "assert", "async", "await", "break", "class", "continue", "def", "del", "elif", "else", "except", "finally", "for", "from", "global", "if", "import", "in", "is", "lambda", "nonlocal", "not", "or", "pass", "raise", "return", "try", "while", "with", "yield":
		return false
	}
	return true
}

// Read accepts a JSON object of at most 64 unique integer parameters.
func Read(input io.Reader) (map[string]int64, error) {
	raw, e := io.ReadAll(io.LimitReader(input, 65537))
	if e != nil {
		return nil, e
	}
	if len(raw) > 65536 {
		return nil, errors.New("parameter data exceeds 64 KiB")
	}
	d := json.NewDecoder(bytes.NewReader(raw))
	d.UseNumber()
	token, e := d.Token()
	if e != nil || token != json.Delim('{') {
		return nil, errors.New("expected a parameter object")
	}
	params := make(map[string]int64)
	for d.More() {
		token, e = d.Token()
		key, ok := token.(string)
		if !ok || e != nil || !name(key) || len(key) > 1024 || len(params) >= 64 {
			return nil, errors.New("invalid name or too many parameters")
		}
		if _, dup := params[key]; dup {
			return nil, errors.New("duplicate parameter")
		}
		token, e = d.Token()
		value, ok := token.(json.Number)
		if e != nil || !ok {
			return nil, errors.New("expected a plain integer")
		}
		number, e := value.Int64()
		if e != nil || number < -1000000 || number > maxStop {
			return nil, errors.New("invalid integer or parameter outside range")
		}
		params[key] = number
	}
	token, e = d.Token()
	if e != nil || token != json.Delim('}') {
		return nil, errors.New("expected the end of an object")
	}
	if _, e = d.Token(); e != io.EOF {
		return nil, errors.New("trailing data")
	}
	return params, nil
}
