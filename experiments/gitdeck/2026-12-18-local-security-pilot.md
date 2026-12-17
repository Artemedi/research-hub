# Gitdeck — local security pilot

## Baseline

- bind only to `127.0.0.1`;
- no public Docker port;
- no `OPENAI_API_KEY` initially;
- least-privilege GitHub token;
- protected `~/.gitdeck` and Docker volume.

## Checks

1. Confirm tokens never appear in browser responses.
2. Compare repositories, traffic, issues, PRs and CI with GitHub API.
3. Verify logout and account removal.
4. Inspect permissions of local storage and snapshots.
5. Check behavior for GitLab and Codeberg separately.
6. Confirm private data is not sent to external AI unless explicitly enabled.

## Gate

No internet-facing deployment until all checks pass and a reverse proxy, TLS and access control are configured.
