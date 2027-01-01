// Command curve prints exact single or batched sums. Requests are independent.
package main

import (
	"bufio"
	"bytes"
	"errors"
	"fmt"
	"io"
	"os"

	"speedups.local/first/curve"
)

const version = "Speedups Curve 1.1.0"
const maxRequests = 128

func process(r io.Reader, w io.Writer, batch bool) error {
	if !batch {
		data, err := io.ReadAll(io.LimitReader(r, curve.MaxBytes+1))
		if err != nil {
			return err
		}
		value, err := curve.Sum(data)
		if err != nil {
			return err
		}
		_, err = fmt.Fprintln(w, value)
		return err
	}

	// Keep only one input line plus all answers. The degree and input
	// bounds restrict each answer to fewer than 500 decimal digits.
	sc := bufio.NewScanner(r)
	sc.Buffer(make([]byte, 4096), curve.MaxBytes+2)
	var answers bytes.Buffer
	count := 0
	for sc.Scan() {
		count++
		if count > maxRequests {
			return errors.New("expected at most 128 requests")
		}
		value, err := curve.Sum(sc.Bytes())
		if err != nil {
			return fmt.Errorf("line %d: %w", count, err)
		}
		fmt.Fprintln(&answers, value)
	}
	if err := sc.Err(); err != nil {
		return err
	}
	if count == 0 {
		return errors.New("empty batch")
	}
	_, err := answers.WriteTo(w)
	return err
}

func run(args []string, stdin io.Reader, stdout io.Writer) error {
	batch := len(args) > 0 && args[0] == "--batch"
	if batch {
		args = args[1:]
	}
	if !batch && len(args) == 1 {
		switch args[0] {
		case "-h", "--help":
			_, err := fmt.Fprintln(stdout, version+"\nusage: speedups-curve [--batch] [FILE|-]\nOne [length,expression] JSON pair, or up to 128 pairs on separate lines with --batch.")
			return err
		case "--version":
			_, err := fmt.Fprintln(stdout, version)
			return err
		}
	}
	if len(args) > 1 {
		return errors.New("expected [--batch] [FILE|-]")
	}
	if len(args) == 0 || args[0] == "-" {
		return process(stdin, stdout, batch)
	}
	file, err := os.Open(args[0])
	if err != nil {
		return err
	}
	defer file.Close()
	return process(file, stdout, batch)
}

func main() {
	if err := run(os.Args[1:], os.Stdin, os.Stdout); err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(2)
	}
}
