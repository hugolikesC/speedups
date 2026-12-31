// Command compare runs the second general method or a fixed application.
package main

import (
	"errors"
	"fmt"
	"math/big"
	"os"

	"speedups.local/ranges/command"
	"speedups.local/ranges/schema"
)

type specialist func(map[string]int64) *big.Int

func run(args []string) error {
	if len(args) == 3 && args[0] == "B" {
		return command.Run(args[1:], os.Stdin, os.Stdout, full)
	}
	if len(args) != 3 || args[0] != "X" {
		return errors.New("expected B FORMULA FILE or X APPLICATION FILE")
	}
	fn := experts[args[1]]
	if fn == nil {
		return errors.New("unknown application")
	}
	f, err := os.Open(args[2])
	if err != nil {
		return err
	}
	defer f.Close()
	params, err := schema.Read(f)
	if err != nil {
		return err
	}
	answer := fn(params)
	if answer == nil {
		return errors.New("no result")
	}
	_, err = fmt.Fprintln(os.Stdout, answer)
	return err
}

func main() {
	if err := run(os.Args[1:]); err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
}
