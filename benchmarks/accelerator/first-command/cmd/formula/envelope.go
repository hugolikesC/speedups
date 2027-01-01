package main

import "encoding/json"

// standardFields accepts the complete JSON grammar, including escapes. The
// fourth slot detects extra fields because even null is a non-nil RawMessage.
func standardFields(line []byte) (string, string, []byte, bool) {
	var fields [4]json.RawMessage
	if err := json.Unmarshal(line, &fields); err != nil || fields[3] != nil || len(fields[2]) == 0 || len(fields[0]) == 0 || len(fields[1]) == 0 || fields[0][0] != '"' || fields[1][0] != '"' {
		return "", "", nil, false
	}
	var command, expr string
	if json.Unmarshal(fields[0], &command) != nil || json.Unmarshal(fields[1], &expr) != nil {
		return "", "", nil, false
	}
	data := fields[2]
	if data[0] != '[' && data[0] != '{' {
		return "", "", nil, false
	}
	switch command {
	case "sum", "ranges", "formula":
		if expr == "" {
			return "", "", nil, false
		}
	case "step", "walk", "curve", "rounded", "grid", "paired":
		if expr != "" {
			return "", "", nil, false
		}
	default:
		return "", "", nil, false
	}
	return command, expr, data, true
}
