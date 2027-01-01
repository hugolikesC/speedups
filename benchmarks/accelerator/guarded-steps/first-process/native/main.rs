//! steprun RULE_FILE SEED TICKS. For small trusted integer rules only.
mod compiler;
mod reader;
#[cfg(test)]
mod tests;

use std::fs::File;
use std::io::{self, Read, Write};

fn integer(s: &str) -> Result<i64, String> {
    let digits = s.strip_prefix('-').unwrap_or(s);
    if digits.is_empty()
        || (digits.starts_with('0') && digits.len() > 1)
        || digits.len() > 19
        || !digits.bytes().all(|c| c.is_ascii_digit())
    {
        return Err("expected a signed decimal integer".into());
    }
    s.parse().map_err(|_| "integer out of range".into())
}

fn run() -> Result<(), String> {
    let args: Vec<_> = std::env::args_os().skip(1).collect();
    if args.len() != 3 {
        return Err("usage: steprun RULE_FILE SEED TICKS".into());
    }
    let seed = integer(args[1].to_str().unwrap_or(""))?;
    let ticks = integer(args[2].to_str().unwrap_or(""))?;
    if !(0..=100_000_000).contains(&ticks) {
        return Err("invalid step count".into());
    }
    let mut bytes = Vec::new();
    File::open(&args[0])
        .and_then(|f| f.take(131073).read_to_end(&mut bytes))
        .map_err(|e| e.to_string())?;
    if bytes.is_empty() || bytes.len() > 131072 || bytes.contains(&0) || !bytes.is_ascii() {
        return Err("expected 1 to 131072 bytes of ASCII without NUL".into());
    }
    let text = std::str::from_utf8(&bytes).map_err(|e| e.to_string())?;
    let rules = reader::read_rules(text)?;
    let compiled = compiler::compile(&rules)?;
    let answer = compiled.run(seed, ticks);
    compiled.release();
    let fields = answer?;
    let text = fields
        .iter()
        .map(i64::to_string)
        .collect::<Vec<_>>()
        .join(", ");
    let comma = if fields.len() == 1 { "," } else { "" };
    let mut out = io::stdout().lock();
    writeln!(out, "({text}{comma})")
        .and_then(|_| out.flush())
        .map_err(|e| e.to_string())
}

fn main() -> std::process::ExitCode {
    match run() {
        Ok(()) => std::process::ExitCode::SUCCESS,
        Err(message) => {
            eprintln!("steprun: {message}");
            std::process::ExitCode::FAILURE
        }
    }
}
