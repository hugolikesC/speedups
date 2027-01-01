package main

// Drop only JSON whitespace. Keep a capacity bound at the returned edge.
func trimRightBO(s []byte) []byte {
	n := len(s)
	for n > 0 {
		switch s[n-1] {
		case ' ', '\r', '\n', '\t':
			n--
		default:
			return s[:n:n]
		}
	}
	return s[:0:0]
}

// Reject DEL and non-ASCII without parsing the payload. If all high bits
// are clear, adding one per byte cannot carry between bytes and sets
// precisely the high bits of bytes that were 127.
func asciiBO(s []byte) bool {
	for len(s) >= 8 {
		w := uint64(s[0]) | uint64(s[1])<<8 | uint64(s[2])<<16 | uint64(s[3])<<24 |
			uint64(s[4])<<32 | uint64(s[5])<<40 | uint64(s[6])<<48 | uint64(s[7])<<56
		if (w|(w+0x0101010101010101))&0x8080808080808080 != 0 {
			return false
		}
		s = s[8:]
	}
	for _, b := range s {
		if b >= 127 {
			return false
		}
	}
	return true
}

func splitBO(line []byte) (string, string, []byte, bool) {
	line = trimRightBO(line)
	end := len(line) - 1
	// The shortest canonical request is ["walk","",[]].
	if len(line) < 14 || line[0] != '[' || line[1] != '"' || line[end] != ']' {
		return "", "", nil, false
	}
	// Predict the literal from its prefix, then check the complete name.
	var cmd string
	switch line[2] {
	case 's':
		cmd = "step"
		if line[3] == 'u' {
			cmd = "sum"
		}
	case 'r':
		cmd = "rounded"
		if line[3] == 'a' {
			cmd = "ranges"
		}
	case 'c':
		cmd = "curve"
	case 'w':
		cmd = "walk"
	default:
		return "", "", nil, false
	}
	i := 2 + len(cmd)
	if string(line[2:i]) != cmd || line[i] != '"' || line[i+1] != ',' {
		return "", "", nil, false
	}
	i += 2
	if line[i] == ' ' {
		i++
	}
	if line[i] != '"' {
		return "", "", nil, false
	}
	i++
	start := i
	if cmd == "sum" || cmd == "ranges" {
		for i < end && line[i] != '"' {
			if line[i] < 32 || line[i] >= 127 || line[i] == '\\' {
				return "", "", nil, false
			}
			i++
		}
		if i == start {
			return "", "", nil, false
		}
	}
	if end-i < 4 || line[i] != '"' || line[i+1] != ',' {
		return "", "", nil, false
	}
	exprEnd := i
	i += 2
	if line[i] == ' ' {
		i++
	}
	// The command decoder must consume exactly one complete JSON value.
	// This lets us peel off the final bracket even with nested strings.
	data := trimRightBO(line[i:end])
	if len(data) < 2 {
		return "", "", nil, false
	}
	last := data[len(data)-1]
	if !((data[0] == '[' && last == ']') || (data[0] == '{' && last == '}')) || !asciiBO(data) {
		return "", "", nil, false
	}
	return cmd, string(line[start:exprEnd]), data, true
}
