#!/usr/bin/env bash
# Run in a clean copy of this directory with pinned checkouts as subdirectories.
set -eu
sha256sum -c freeze
python gold.py
sha256sum -c freeze
for project in flask fastapi django; do
    package=$project
    if [ "$project" = flask ]; then package=src/flask; fi
    mkdir -p "corpus/$project"
    git -C "$project" archive HEAD "$package" | tar -C "corpus/$project" -xf -
    unshare -Urn python index.py "$project" > "$project-index.json"
done
python batch.py
node score.cjs
python stats.py
