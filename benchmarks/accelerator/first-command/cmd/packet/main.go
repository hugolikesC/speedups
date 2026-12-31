// Command packet handles a list of integer jobs without persistent state.
package main

import (
	"bytes"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"os"

	tables "speedups.local/query/command"
	joinsum "speedups.local/query/solver"
	ranges "speedups.local/ranges/command"
	polynomial "speedups.local/ranges/solver"
	steps "speedups.local/steps/command"
	updates "speedups.local/steps/solver"
	walks "speedups.local/walks/command"
	paths "speedups.local/walks/engines/AA"
)

const (
	maxBytes = 32 << 20
	maxJobs  = 128
	version  = "Speedups Packet 1.0.0"
	help     = version + `

  speedups-packet FILE     Read up to 128 JSON lines
  speedups-packet -        Use standard input

Each line contains [command,expression,data]. Use sum or ranges with a
formula, or step or walk with an empty expression. Results are written
in order, one per line, after every job has succeeded. Input and output
are each limited to 32 MiB. See the guide for per-command limits.`
)

func calculate(line []byte, out io.Writer) error {
	// A fourth slot detects extra fields without growing a slice for every value.
	var fields [4]json.RawMessage
	if err := json.Unmarshal(line, &fields); err != nil {
		return errors.New("expected one JSON request")
	}
	if fields[2] == nil || fields[3] != nil || len(fields[0]) == 0 || len(fields[1]) == 0 || fields[0][0] != '"' || fields[1][0] != '"' {
		return errors.New("expected [command,expression,data]")
	}
	var name, expr string
	if json.Unmarshal(fields[0], &name) != nil || json.Unmarshal(fields[1], &expr) != nil {
		return errors.New("expected string command and expression")
	}
	raw := bytes.NewReader(fields[2])
	if (name == "step" || name == "walk") && expr != "" {
		return errors.New("step and walk must use an empty expression")
	}
	switch name {
	case "sum":
		return tables.Run([]string{expr, "-"}, raw, out, joinsum.Solve)
	case "ranges":
		return ranges.Run([]string{expr, "-"}, raw, out, polynomial.Solve)
	case "step":
		return steps.Run([]string{"-"}, raw, out, updates.Solve)
	case "walk":
		return walks.Run([]string{"-"}, raw, out, paths.Solve)
	default:
		return errors.New("unknown command")
	}
}

type limited struct{ b bytes.Buffer }

func (w *limited) Write(p []byte) (int, error) {
	if len(p) > maxBytes-w.b.Len() {
		return 0, errors.New("results exceed 32 MiB")
	}
	return w.b.Write(p)
}

func run(in io.Reader, out io.Writer) error {
	raw, err := io.ReadAll(io.LimitReader(in, maxBytes+1))
	if err != nil {
		return err
	}
	if len(raw) == 0 || len(raw) > maxBytes {
		return errors.New("expected 1 byte through 32 MiB")
	}
	var result limited
	for i := 1; len(raw) > 0; i++ {
		if i > maxJobs {
			return errors.New("expected at most 128 requests")
		}
		var line []byte
		line, raw, _ = bytes.Cut(raw, []byte{'\n'})
		if err := calculate(line, &result); err != nil {
			return fmt.Errorf("line %d: %w", i, err)
		}
	}
	_, err = result.b.WriteTo(out)
	return err
}

func command(args []string, input io.Reader, output io.Writer) error {
	if len(args) != 1 {
		return errors.New("expected a file name, - or --help")
	}
	switch args[0] {
	case "--help", "-h":
		_, err := fmt.Fprintln(output, help)
		return err
	case "--version":
		_, err := fmt.Fprintln(output, version)
		return err
	case "-":
		return run(input, output)
	}
	f, err := os.Open(args[0])
	if err != nil {
		return err
	}
	defer f.Close()
	return run(f, output)
}

func main() {
	if err := command(os.Args[1:], os.Stdin, os.Stdout); err != nil {
		fmt.Fprintln(os.Stderr, "speedups-packet:", err)
		os.Exit(1)
	}
}
