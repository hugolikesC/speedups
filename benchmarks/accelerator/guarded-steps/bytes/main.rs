//! Run a restricted, trusted Python byte loop once, including all setup.
#[path = "../first-process/native/hybrid/interpreter.rs"]
mod interpreter;

mod reader {
    #![allow(dead_code)]
    include!("../first-process/native/reader.rs");
    include!("../first-process/native/hybrid/binding/ordinary/command/lower.rs");
    include!("scan.rs");
}

mod emitter {
    #![allow(dead_code, unused_imports)]
    include!(env!("BYTE_EMITTER"));
    include!("jit.rs");
}

mod tables;

use std::fs::File;
use std::io::{Read, Write};

fn read(path: &std::ffi::OsStr, limit: usize) -> Result<Vec<u8>, String> {
    let f = File::open(path).map_err(|e| e.to_string())?;
    let n = f.metadata().map_err(|e| e.to_string())?.len();
    if n > limit as u64 {
        return Err("input too long".into());
    }
    let mut out = Vec::with_capacity(n as usize);
    f.take(limit as u64 + 1)
        .read_to_end(&mut out)
        .map_err(|e| e.to_string())?;
    if out.len() > limit {
        return Err("input too long".into());
    }
    Ok(out)
}

fn calculate(scan: &reader::Scan, data: &[u8], plain: bool) -> Result<(Vec<i64>, String), String> {
    let n = scan.initial.len();
    let mut eval = interpreter::Interpreter::new(&scan.step, n + 1, n)?;
    if eval.nodes * data.len() > 25_000_000_000 {
        return Err("body too large for input".into());
    }
    if !plain && data.len() <= 256 {
        let mut state = scan.initial.clone();
        for &x in data {
            state.push(x as i64);
            state = eval.run(&state)?;
        }
        return Ok((state, "direct".into()));
    }
    if !plain && data.len() >= 16_384 {
        if let Some(value) = tables::try_run(scan, data, &mut eval) {
            return Ok(value);
        }
    }
    Ok((emitter::native(scan, data)?, "native".into()))
}

fn answer() -> Result<(), String> {
    let mut args: Vec<_> = std::env::args_os().skip(1).collect();
    let mut report = false;
    let mut timing = false;
    let mut plain = false;
    while let Some(s) = args.first() {
        if s == "--report" {
            report = true;
        } else if s == "--measure" {
            timing = true;
        } else if s == "--native" {
            plain = true;
        } else {
            break;
        }
        args.remove(0);
    }
    if args.len() != 4 {
        return Err("usage: bytestep [--report] [--native] FILE FUNCTION DATA SEED".into());
    }
    let seed = args[3]
        .to_str()
        .and_then(|s| s.parse::<i64>().ok())
        .ok_or("expected signed seed")?;
    let source = read(&args[0], 131072)?;
    let data = read(&args[2], 100_000_000)?;
    let clock = timing.then(std::time::Instant::now);
    let scan = reader::scan(&source, args[1].to_str().unwrap_or(""), seed)?;
    let (state, method) = calculate(&scan, &data, plain)?;
    let value = scan.result(&state)?;
    let elapsed = clock.map(|t| t.elapsed().as_nanos());
    let mut out = std::io::stdout().lock();
    if let Some(ns) = elapsed {
        writeln!(out, "{method} {ns}").map_err(|e| e.to_string())?;
    }
    if report {
        writeln!(out, "{method} {}", data.len()).map_err(|e| e.to_string())?;
    }
    writeln!(out, "{value}")
        .and_then(|_| out.flush())
        .map_err(|e| e.to_string())
}

fn main() -> std::process::ExitCode {
    if let Err(err) = answer() {
        eprintln!("bytestep: {err}");
        std::process::ExitCode::FAILURE
    } else {
        std::process::ExitCode::SUCCESS
    }
}
