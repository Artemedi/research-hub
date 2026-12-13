// Synthetic file only. Exercise the original file and jobs modules without the GUI.
#![allow(dead_code)]
mod file;
mod jobs;

use file::{OpenMode, Source};
use std::fs::File;
use std::os::unix::fs::{FileExt, MetadataExt};
use std::path::Path;

fn main() -> std::io::Result<()> {
    let path = Path::new("/data/sparse.log");
    let len = 50u64 << 30;
    let marks = [0, 65531, (1 << 28) - 5, (1 << 32) - 5, (1 << 35) - 5, len - 16];
    let input = File::create(path)?;
    input.set_len(len)?;
    for (i, offset) in marks.iter().enumerate() {
        let marker = format!("line-{:010}\n", i);
        assert_eq!(marker.len(), 16);
        input.write_all_at(marker.as_bytes(), *offset)?;
    }
    assert!(input.metadata()?.blocks() * 512 < 1024 * 1024);
    drop(input);
    for mode in [OpenMode::Auto, OpenMode::Chunked] {
        let source = Source::open(path, mode)?;
        assert_eq!(source.len(), len);
        for (i, &offset) in marks.iter().enumerate().rev() {
            let expected = format!("line-{:010}\n", i);
            assert_eq!(&*source.read(offset..offset + 16)?, expected.as_bytes());
            let mut buffer = [0u8; 16];
            source.read_into(offset, &mut buffer)?;
            assert_eq!(buffer, expected.as_bytes());
        }
        assert_eq!(&*source.read(1_000_000..1_000_016)?, &[0u8; 16]);
        assert_eq!(&*source.read(len - 1..len + 32)?, b"\n");
        assert!(source.read(len..len + 1)?.is_empty());
        assert!(!source.has_io_error());
        println!("EVIDENCE BigText backing={} length={} markers=6 methods=2 boundary_controls=3",
                 source.kind_name(), source.len());
    }
    Ok(())
}
