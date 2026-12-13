#!/usr/bin/env bash
# Synthetic changes only. Do not mount or inspect any project working tree.
set -eu
source /lab/fingerprint.sh
export HOME=$(mktemp -d)
cd "$HOME"
git init -q sample
cd sample
printf 'a\n' > tracked
git add tracked
git -c user.name=Fixture -c user.email=fixture@example.invalid commit -qm base
os_find_repos
test "${#OS_REPOS[@]}" -eq 1
snapshot() {
    os_fingerprint
    observed=$OS_FINGERPRINT
    expected=$(git ls-files -co --exclude-standard -z | sort -z | xargs -0 sha256sum | sha256sum)
}
snapshot
compare() {
    before=$observed
    reference=$expected
    snapshot
    changed=no
    detected=no
    if [[ $expected != "$reference" ]]; then changed=yes; fi
    if [[ $observed != "$before" ]]; then detected=yes; fi
    echo "EVIDENCE OpenSteps $1 changed=$changed detected=$detected"
    test "$changed" = "$2"
    test "$detected" = "$3"
}
compare stable no no
printf 'b\n' > tracked
compare tracked-first yes yes
printf 'c\n' > tracked
compare tracked-second yes yes
printf 'draft-1\n' > notes
compare new-file yes yes
printf 'draft-2\n' > notes
compare untracked-edit yes no
git add notes
snapshot
printf 'draft-3\n' > notes
compare staged-edit yes yes
