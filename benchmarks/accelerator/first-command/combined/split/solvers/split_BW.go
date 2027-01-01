package main

// splitBW recognizes the compact three-field envelope. The downstream decoder
// must consume the returned payload as exactly one object or array.
func splitBW(line []byte) (string, string, []byte, bool) {
	end := len(line) - 1
	// Even the shortest request needs 14 bytes. All six prefix tests fit.
	if end < 13 || line[0] != '[' || line[1] != '"' || line[end] != ']' {
		return "", "", nil, false
	}
	// Match the closing quote and comma too. Return immutable literal names.
	var command string
	switch {
	case string(line[2:7]) == `sum",`:
		command = "sum"
	case string(line[2:10]) == `ranges",`:
		command = "ranges"
	case string(line[2:8]) == `walk",`:
		command = "walk"
	case string(line[2:8]) == `step",`:
		command = "step"
	case string(line[2:9]) == `curve",`:
		command = "curve"
	case string(line[2:11]) == `rounded",`:
		command = "rounded"
	default:
		return "", "", nil, false
	}

	i := len(command) + 4
	if line[i] == ' ' {
		i++
	}
	if line[i] != '"' {
		return "", "", nil, false
	}
	i++
	start := i
	// Reserve a closing quote, comma and at least two payload bytes.
	for i < end-4 && line[i] != '"' {
		b := line[i]
		if b < ' ' || b >= 127 || b == '\\' {
			return "", "", nil, false
		}
		i++
	}
	if i > end-4 || line[i] != '"' || line[i+1] != ',' {
		return "", "", nil, false
	}
	if (i > start) != (command == "sum" || command == "ranges") {
		return "", "", nil, false
	}

	pos := i + 2
	if line[pos] == ' ' {
		pos++
	}
	data := line[pos:end:end]
	first, last := data[0], data[len(data)-1]
	if !((first == '[' && last == ']') || (first == '{' && last == '}')) {
		return "", "", nil, false
	}
	// Leave quoting, nesting and token boundaries inside data to its decoder.
	if !asciiBW(data) {
		return "", "", nil, false
	}
	return command, string(line[start:i]), data, true
}

// asciiBW also rejects raw DEL. Check eight bytes at once on long payloads.
func asciiBW(b []byte) bool {
	for len(b) >= 8 {
		w := uint64(b[0]) | uint64(b[1])<<8 | uint64(b[2])<<16 | uint64(b[3])<<24 |
			uint64(b[4])<<32 | uint64(b[5])<<40 | uint64(b[6])<<48 | uint64(b[7])<<56
		// A high bit already set rejects the block. Otherwise adding one to
		// each byte cannot carry into its neighbor and exposes every DEL.
		if (w|(w+0x0101010101010101))&0x8080808080808080 != 0 {
			return false
		}
		b = b[8:]
	}
	for _, v := range b {
		if v >= 127 {
			return false
		}
	}
	return true
}
