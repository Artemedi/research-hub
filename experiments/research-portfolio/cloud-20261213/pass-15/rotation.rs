// Exercise two unmodified reader modules in an isolated sparse tmpfs.
#![allow(dead_code)]
mod file;
mod jobs;

use file::{OpenMode, Source};
use std::fs::{self, File};
use std::io;
use std::os::unix::fs::{FileExt, MetadataExt};
use std::path::Path;
use std::time::Instant;

fn key(path: &Path) -> io::Result<(u64, u64)> {
    let m = path.metadata()?;
    Ok((m.dev(), m.ino()))
}

fn install(path: &Path, len: u64, generation: usize) -> io::Result<()> {
    let tmp = path.with_extension("next");
    let handle = File::create(&tmp)?;
    handle.set_len(len)?;
    handle.write_all_at(format!("line-{:010}\n", generation).as_bytes(), len - 16)?;
    assert!(handle.metadata()?.blocks()*512 < 1024*1024);
    fs::rename(tmp, path)
}

fn main() -> io::Result<()> {
    let path = Path::new("/data/rotating.log");
    for gib in [1u64, 10, 50] {
        let len = gib << 30;
        for chunk in [false, true] {
            let mode = || if chunk { OpenMode::Chunked } else { OpenMode::Auto };
            install(path, len, 0)?;
            let mut reader = Source::open(path, mode())?;
            let mut identity = key(path)?;
            let mut wrong = [0; 2];
            let mut elapsed = [0u128; 2];
            let mut opened = 0;
            for step in 0..6 {
                let generation = (step + 1)/2;
                let replace = step%2 == 1;
                if replace {
                    install(path, len, generation)?;
                }
                let mut expected = [0; 16];
                File::open(path)?.read_exact_at(&mut expected, len - 16)?;
                assert_eq!(&expected[..], format!("line-{:010}\n", generation).as_bytes());
                let start = Instant::now();
                let stale = &*reader.read(len-16..len)? != &expected[..];
                elapsed[0] += start.elapsed().as_nanos();
                wrong[0] += stale as usize;
                assert_eq!(stale, replace);
                let start = Instant::now();
                let next = key(path)?;
                if next != identity {
                    assert!(replace);
                    reader = Source::open(path, mode())?;
                    identity = next;
                    opened += 1;
                }
                wrong[1] += (&*reader.read(len-16..len)? != &expected[..]) as usize;
                elapsed[1] += start.elapsed().as_nanos();
                assert!(!reader.has_io_error());
            }
            fs::remove_file(path)?;
            assert_eq!(key(path).unwrap_err().kind(), io::ErrorKind::NotFound);
            assert_eq!(wrong, [3,0]);
            assert_eq!(opened, 3);
            println!("EVIDENCE ROTATE {} {} wrong={:?} reopened={} ns={:?} absent=1",
                     gib, reader.kind_name(), wrong, opened, elapsed);
        }
    }
    Ok(())
}
