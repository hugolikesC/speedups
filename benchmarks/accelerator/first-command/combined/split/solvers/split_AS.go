package main

func spaceAS(b byte) bool {
	return b == ' ' || b == '\t' || b == '\n' || b == '\r'
}

func trimAS(p []byte) []byte {
	for len(p) != 0 && spaceAS(p[0]) {
		p = p[1:]
	}
	for len(p) != 0 && spaceAS(p[len(p)-1]) {
		p = p[:len(p)-1]
	}
	return p
}

// Reject DEL and high bytes without decoding any nested strings. A byte
// below 127 has its high bit clear both before and after adding one.
// A carry between bytes can only come from an already invalid byte.
func asciiAS(p []byte) bool {
	for len(p) >= 8 {
		w := uint64(p[0]) | uint64(p[1])<<8 | uint64(p[2])<<16 | uint64(p[3])<<24 |
			uint64(p[4])<<32 | uint64(p[5])<<40 | uint64(p[6])<<48 | uint64(p[7])<<56
		if (w|(w+0x0101010101010101))&0x8080808080808080 != 0 {
			return false
		}
		p = p[8:]
	}
	for _, b := range p {
		if b >= 127 {
			return false
		}
	}
	return true
}

func splitAS(line []byte) (string, string, []byte, bool) {
	line = trimAS(line)
	// A shortest request is ["sum","x",[]]. Even a seven-byte command
	// leaves at least two bytes before the outer closing bracket here.
	if len(line) < 14 || line[0] != '[' || line[1] != '"' || line[len(line)-1] != ']' {
		return "", "", nil, false
	}
	// Match the complete command and delimiter, keeping a literal string.
	var command string
	switch {
	case string(line[2:7]) == `sum",`:
		command = "sum"
	case string(line[2:10]) == `ranges",`:
		command = "ranges"
	case string(line[2:8]) == `step",`:
		command = "step"
	case string(line[2:8]) == `walk",`:
		command = "walk"
	case string(line[2:9]) == `curve",`:
		command = "curve"
	case string(line[2:11]) == `rounded",`:
		command = "rounded"
	default:
		return "", "", nil, false
	}
	body := line[4+len(command) : len(line)-1]
	if body[0] == ' ' {
		body = body[1:]
	}
	if len(body) < 5 || body[0] != '"' {
		return "", "", nil, false
	}
	end := 1
	if command == "sum" || command == "ranges" {
		// Reserve a closing quote, comma and at least two container bytes.
		for end < len(body)-4 && body[end] != '"' {
			b := body[end]
			if b < 32 || b >= 127 || b == '\\' {
				return "", "", nil, false
			}
			end++
		}
		if end == 1 {
			return "", "", nil, false
		}
	}
	if body[end] != '"' || body[end+1] != ',' {
		return "", "", nil, false
	}
	// Leave the complete interior to the solver, including the check that
	// the data slice holds exactly one value with no trailing tokens.
	data := trimAS(body[end+2:])
	if len(data) < 2 {
		return "", "", nil, false
	}
	left, right := data[0], data[len(data)-1]
	if !(left == '[' && right == ']' || left == '{' && right == '}') || !asciiAS(data) {
		return "", "", nil, false
	}
	return command, string(body[1:end]), data[:len(data):len(data)], true
}
