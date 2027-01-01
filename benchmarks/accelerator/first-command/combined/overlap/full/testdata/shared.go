package main

import (
	"bytes"
	"errors"
	"fmt"
	"io"
)

// Append exactly the earlier answer. Bytes can point into the same buffer.
// Buffer.Write handles overlap, and an allocation leaves the old slice alive.
func replayLine(result *limited, start, stop int) error {
	_, err := result.Write(result.b.Bytes()[start:stop])
	return err
}

func run(in io.Reader, out io.Writer) error {
	raw, err := io.ReadAll(io.LimitReader(in, maxBytes+1))
	if err != nil {
		return err
	}
	if len(raw) == 0 || len(raw) > maxBytes {
		return errors.New("expected 1 byte through 32 MiB")
	}
	// Split at most 128 lines. An earlier invalid request takes precedence
	// over any excess line, as it does when reading one line at a time.
	var storage [maxJobs][]byte
	lines := storage[:0]
	for len(raw) != 0 && len(lines) < maxJobs {
		var line []byte
		line, raw, _ = bytes.Cut(raw, []byte{'\n'})
		lines = append(lines, line)
	}
	var first [maxJobs]uint8
	repeatCI(lines, &first)
	var offsets [maxJobs + 1]int
	var result limited
	for i, line := range lines {
		j := int(first[i])
		if j == i {
			err = calculate(line, &result)
		} else {
			err = replayLine(&result, offsets[j], offsets[j+1])
		}
		if err != nil {
			return fmt.Errorf("line %d: %w", i+1, err)
		}
		offsets[i+1] = result.b.Len()
	}
	if len(raw) != 0 {
		return errors.New("expected at most 128 requests")
	}
	_, err = result.b.WriteTo(out)
	return err
}
