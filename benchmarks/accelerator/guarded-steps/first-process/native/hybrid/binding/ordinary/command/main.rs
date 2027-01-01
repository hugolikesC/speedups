//! A single trusted, isolated for-loop supplied as a Python source file.
//! Input is parsed as data. The program never launches a Python interpreter.
#![forbid(unsafe_code)]

#[path = "../../../interpreter.rs"]
mod interpreter;
mod reader {
    #![allow(dead_code)]
    include!("../../../../reader.rs");
    include!("lower.rs");
}

use std::fs::File;
use std::io::{self, Read, Write};

fn integer(s: &str) -> Result<i64, String> {
    let digits = s.strip_prefix('-').unwrap_or(s);
    if digits.is_empty()
        || (digits.starts_with('0') && digits.len() > 1)
        || digits.len() > 19
        || !digits.bytes().all(|c| c.is_ascii_digit())
    {
        return Err("expected a decimal integer".into());
    }
    s.parse()
        .map_err(|_| "integer outside signed 64 bits".into())
}

fn main() -> std::process::ExitCode {
    match run() {
        Ok(()) => std::process::ExitCode::SUCCESS,
        Err(e) => {
            eprintln!("looprun: {e}");
            std::process::ExitCode::FAILURE
        }
    }
}

fn run() -> Result<(), String> {
    let mut args: Vec<_> = std::env::args_os().skip(1).collect();
    let report = args.first().is_some_and(|s| s == "--report");
    if report {
        args.remove(0);
    }
    if args.len() < 2 || args.len() > 18 {
        return Err("usage: looprun [--report] FILE FUNCTION [INTEGER ...]".into());
    }
    let values = args[2..]
        .iter()
        .map(|v| integer(v.to_str().unwrap_or("")))
        .collect::<Result<Vec<_>, _>>()?;
    let mut bytes = Vec::new();
    File::open(&args[0])
        .and_then(|f| f.take(131073).read_to_end(&mut bytes))
        .map_err(|e| e.to_string())?;
    let answer = reader::solve(&bytes, args[1].to_str().unwrap_or(""), &values)?;
    let mut out = io::stdout().lock();
    if report {
        let w = answer.work;
        writeln!(
            out,
            "{} {} {} {} {}",
            w.concrete, w.polynomial, w.cycle, w.native, w.proofs
        )
        .map_err(|e| e.to_string())?;
    }
    writeln!(out, "{}", answer.value)
        .and_then(|_| out.flush())
        .map_err(|e| e.to_string())
}
