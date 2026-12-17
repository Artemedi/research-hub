# UltraReview — LinkUnzip

## Verdict

**QUALIFIED FOR LOCAL DATA EXTRACTION / LARGE ARCHIVE EXPERIMENTS**

## Evidence

LinkUnzip is a GPL-3.0-or-later Manifest V3 extension. It reads ZIP indexes and selected entries through range requests, avoids saving the complete archive, validates size and CRC-32 before exposing files, rejects traversal paths and renders HTML previews as source.

The repository and privacy policy state that files stay local and requests go only to the chosen archive host. Optional login use is site-scoped and requires permission.

## Risks

- CRC-32 is integrity checking, not authenticity.
- Archive bombs and nested archive amplification require independent testing.
- Extension permissions include downloads, scripting, nativeMessaging, activeTab and optional all-URL access.
- The optional Windows helper is not code-signed and needs release hash verification.
- Chrome Web Store and website versions may lag or differ.
- Passwords are stated to stay in memory, but this needs a runtime check for crash and storage paths.

## Project fit

| Target | Fit | Status |
|---|---:|---|
| AKUZ incident bundles | High | SHORTLIST |
| Research Hub | High | QUALIFIED FOR LOCAL USE |
| HolmesGPT pilot | Medium/High | HYPOTHESIS |
| DSH datasets | Medium | HYPOTHESIS |
| CircumVolve | Low | NO_FIT |

## Decision

Use browser-only mode on Bazzite for large log and evidence archives. Do not install the Windows helper until its signature, hashes and native messaging protocol are independently checked.
