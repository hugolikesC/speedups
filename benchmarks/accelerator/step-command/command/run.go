// Package command checks and evaluates one repeating update schedule.
package command

import (
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"math/big"
	"os"
)

const maxBytes = 128 << 10

type Solve func([]int64, [][][]int64, int64) ([]*big.Int, bool)

type Job struct {
	State    []int64
	Schedule [][][]int64
	Ticks    int64
}

func validRow(row []int64, n int) bool {
	if len(row) != n {
		return false
	}
	for _, x := range row {
		if x < -1000000 || x > 1000000 {
			return false
		}
	}
	return true
}

// Read the exact JSON tuple [state,schedule,ticks]. Restrict the alphabet
// before decoding so null and exponential or fractional forms cannot silently
// change the interpretation of a field.
func Read(r io.Reader) (Job, error) {
	raw, err := io.ReadAll(io.LimitReader(r, maxBytes+1))
	if err != nil {
		return Job{}, err
	}
	if len(raw) > maxBytes {
		return Job{}, errors.New("expected at most 128 KiB")
	}
	for _, x := range raw {
		switch x {
		case '[', ']', ' ', 9, 10, 13, ',', '-':
		default:
			if x < '0' || x > '9' {
				return Job{}, errors.New("expected arrays and signed integers")
			}
		}
	}
	var fields []json.RawMessage
	if err := json.Unmarshal(raw, &fields); err != nil || len(fields) != 3 {
		return Job{}, errors.New("expected [state,schedule,ticks]")
	}
	var job Job
	if json.Unmarshal(fields[0], &job.State) != nil || json.Unmarshal(fields[1], &job.Schedule) != nil || json.Unmarshal(fields[2], &job.Ticks) != nil {
		return Job{}, errors.New("invalid field type or integer")
	}
	d := len(job.State)
	if d < 1 || d > 16 || !validRow(job.State, d) {
		return Job{}, errors.New("expected 1 to 16 initial fields within one million of zero")
	}
	if len(job.Schedule) < 1 || len(job.Schedule) > 16 {
		return Job{}, errors.New("expected 1 to 16 update steps")
	}
	if job.Ticks < 0 || job.Ticks > 1000000000000000 {
		return Job{}, errors.New("expected 0 to 10^15 individual steps")
	}
	for _, step := range job.Schedule {
		if len(step) != d {
			return Job{}, errors.New("one row required for each state field")
		}
		for _, row := range step {
			if !validRow(row, d+1) {
				return Job{}, errors.New("invalid row width or coefficient outside allowed range")
			}
		}
	}
	return job, nil
}

func Run(args []string, input io.Reader, output io.Writer, solve Solve) error {
	if len(args) != 1 {
		return fmt.Errorf("usage: speedups-step FILE (use - for stdin)")
	}
	if args[0] != "-" {
		f, err := os.Open(args[0])
		if err != nil {
			return err
		}
		defer f.Close()
		input = f
	}
	job, err := Read(input)
	if err != nil {
		return err
	}
	result, ok := solve(job.State, job.Schedule, job.Ticks)
	if !ok || len(result) != len(job.State) {
		return errors.New("unable to complete within the arithmetic budget")
	}
	for _, v := range result {
		if v == nil || v.BitLen() > 4096 {
			return errors.New("expected fields of at most 4096 bits")
		}
	}
	return json.NewEncoder(output).Encode(result)
}
