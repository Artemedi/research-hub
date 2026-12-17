# LinkUnzip — range extraction protocol

## Goal

Verify that selected files can be extracted without saving the whole archive and that results match a conventional full download.

## Checks

1. Use a public ZIP with a known SHA-256.
2. Record HTTP Range requests and total bytes.
3. Extract one selected file and compare its SHA-256 with full-download extraction.
4. Confirm the full archive is absent from disk.
5. Test traversal path, nested archive and password-protected fixture.
6. Test a bounded zip-bomb fixture with CPU, RAM and output-size limits.
7. Verify password is absent from extension storage and resume files.
8. Check extension permissions and optional host access.

## Gate

Accept for routine local use only when selected output matches the full-download oracle, traversal is blocked, no unexpected upload occurs and resource limits prevent unbounded expansion.
