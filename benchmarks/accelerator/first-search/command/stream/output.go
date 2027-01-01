// Write result rows in bounded chunks after validating the whole request.
package main

import (
	"errors"
	"io"
	"math/bits"
)

const flushAt = 32768

// A valid request contains only valid UTF-8 file names and labels. Escape
// the same control characters and Unicode line breaks as Go's JSON encoder
// with HTML escaping off. Invalid bytes are allowed only in numeric mode.
func quoted(dst, raw []byte) []byte {
	const hex = "0123456789abcdef"
	dst = append(dst, '"')
	start := 0
	for i := 0; i < len(raw); i++ {
		c := raw[i]
		if c >= ' ' && c != '"' && c != '\\' {
			if c != 0xe2 || i+2 >= len(raw) || raw[i+1] != 0x80 || (raw[i+2] != 0xa8 && raw[i+2] != 0xa9) {
				continue
			}
		}
		dst = append(dst, raw[start:i]...)
		dst = append(dst, '\\')
		switch c {
		case '"', '\\':
			dst = append(dst, c)
		case '\n':
			dst = append(dst, 'n')
		case '\r':
			dst = append(dst, 'r')
		case '\f':
			dst = append(dst, 'f')
		case '\t':
			dst = append(dst, 't')
		case '\b':
			dst = append(dst, 'b')
		case 0xe2:
			dst = append(dst, 'u', '2', '0', '2', hex[raw[i+2]&15])
			i += 2
		default:
			dst = append(dst, 'u', '0', '0', hex[c>>4], hex[c&15])
		}
		start = i + 1
	}
	return append(append(dst, raw[start:]...), '"')
}

func validate(paths []string, words [][]byte, matches []uint64, stride int, labels bool) error {
	if stride == 0 || len(matches) != len(paths)*stride {
		return errors.New("unexpected match matrix")
	}
	// All padding and label limits are checked before any byte is emitted.
	left := labelBudget
	for i, name := range paths {
		row := matches[i*stride : (i+1)*stride]
		if rem := len(words) % 64; rem != 0 && row[stride-1]>>rem != 0 {
			return errors.New("invalid result padding")
		}
		if labels {
			left -= len(name)
			for j, v := range row {
				for v != 0 {
					left -= len(words[64*j+bits.TrailingZeros64(v)]) + 8
					v &= v - 1
				}
			}
			if left < 0 {
				return errors.New("label output too large, omit --labels")
			}
		}
	}
	return nil
}

func send(w io.Writer, buf []byte) error {
	n, err := w.Write(buf)
	if err == nil && n != len(buf) {
		return io.ErrShortWrite
	}
	return err
}

func output(w io.Writer, paths []string, words [][]byte, matches []uint64, labels bool) error {
	stride := (len(words) + 63) / 64
	if err := validate(paths, words, matches, stride, labels); err != nil {
		return err
	}
	buf := make([]byte, 1, 2048)
	buf[0] = '['
	for i, name := range paths {
		row := matches[i*stride : (i+1)*stride]
		if i != 0 {
			buf = append(buf, ',')
		}
		if !labels {
			buf = appendAY(buf, row)
		} else {
			buf = append(buf, "{\"file\":"...)
			buf = quoted(buf, []byte(name))
			buf = append(buf, ",\"terms\":["...)
			first := true
			for j, v := range row {
				for v != 0 {
					if !first {
						buf = append(buf, ',')
					}
					first = false
					buf = quoted(buf, words[j*64+bits.TrailingZeros64(v)])
					v &= v - 1
					if len(buf) >= flushAt {
						if err := send(w, buf); err != nil {
							return err
						}
						buf = buf[:0]
					}
				}
			}
			buf = append(buf, ']', '}')
		}
		if len(buf) >= flushAt {
			if err := send(w, buf); err != nil {
				return err
			}
			buf = buf[:0]
		}
	}
	return send(w, append(buf, ']', '\n'))
}
