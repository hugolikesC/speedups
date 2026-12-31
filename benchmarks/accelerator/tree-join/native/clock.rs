//! The parent process waits for the full output and process exit for every child.
//! Run only on the study's trusted parent-generated inputs and executable paths.
#![forbid(unsafe_code)]
use std::env;
use std::fs;
use std::io::{self, Write};
use std::process::Command;
use std::time::Instant;

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let args: Vec<_> = env::args_os().skip(1).collect();
    if args.len() != 6 {
        return Err("expected PROGRAM INPUT ANSWER PYTHON RUNNER ORDER".into());
    }
    let expected = fs::read(&args[2])?;
    let mut out = io::stdout().lock();
    for tag in args[5].to_str().ok_or("bad schedule")?.bytes() {
        let mut cmd = match tag {
            b'C' | b'E' => {
                let mut c = Command::new(&args[0]);
                c.arg(if tag == b'C' { "CR" } else { "ENUM" });
                c
            }
            b'P' | b'S' | b'Q' => {
                let mut c = Command::new(&args[3]);
                c.arg("-IBS").arg(&args[4]).arg((tag as char).to_string());
                c
            }
            _ => return Err("unknown method".into()),
        };
        cmd.arg(&args[1]);
        let start = Instant::now();
        let response = cmd.output()?;
        let nanos = start.elapsed().as_nanos();
        let ok =
            response.status.success() && response.stdout == expected && response.stderr.is_empty();
        writeln!(&mut out, "{} {} {}", tag as char, nanos, u8::from(ok))?;
        out.flush()?;
        if !ok {
            return Err("invalid reply or child failure".into());
        }
    }
    Ok(())
}
