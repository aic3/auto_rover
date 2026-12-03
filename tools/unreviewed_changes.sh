#!/usr/bin/env bash
# List what changed after a reviewed commit, other than docs/status/ and
# clean merges from main. The steward runs it before merging: anything it
# prints needs a code review first.
#
#   tools/unreviewed_changes.sh REVIEWED [MAIN_REF]
#
# REVIEWED is the commit_id of the latest pr-review review. MAIN_REF defaults
# to origin/main, which you should fetch first.
#
# Exit codes: 0 nothing unreviewed, 1 it printed unreviewed changes,
# 2 bad arguments or a git error. It fails closed: anything but 0 blocks the
# merge. Needs git 2.36 or newer for --remerge-diff.
set -euo pipefail

reviewed="${1:-}"
main_ref="${2:-origin/main}"
if [ -z "$reviewed" ] || ! git merge-base --is-ancestor "$reviewed" HEAD 2>/dev/null; then
  echo "not a commit on this branch: '$reviewed'" >&2
  exit 2
fi
if ! git rev-parse --verify --quiet "$main_ref^{commit}" >/dev/null; then
  echo "no such ref: '$main_ref' (run git fetch origin main)" >&2
  exit 2
fi

# Plain file names, even for non-ASCII ones.
g() { git -c core.quotePath=false "$@"; }

found=0
report() { echo "$1"; found=1; }

# Capture each git call first: a failure inside a process substitution or a
# for-loop word list wouldn't stop the script.
if ! files="$(g log --first-parent --no-merges --no-renames --format= --name-only "$reviewed..HEAD" | sort -u)"; then
  exit 2
fi
if ! merges="$(g rev-list --first-parent --merges "$reviewed..HEAD")"; then
  exit 2
fi

# Files changed by the branch's own commits. --no-renames lists both sides of
# a rename, so moving a file into docs/status/ still shows where it came from.
while IFS= read -r file; do
  case "$file" in
    "" | docs/status/*) ;;
    *) report "changed: $file" ;;
  esac
done <<<"$files"

# Merges must bring in main and nothing else, with no hand edits.
for merge in $merges; do
  if ! parents="$(g rev-list --no-walk --parents "$merge")"; then
    exit 2
  fi
  if [ "$(wc -w <<<"$parents")" -gt 3 ]; then
    report "octopus merge: $merge"      # --remerge-diff can't check these
    continue
  fi
  if ! g merge-base --is-ancestor "$merge^2" "$main_ref"; then
    report "merge not from $main_ref: $merge"
  fi
  if ! edited="$(g show --remerge-diff --format= --name-only "$merge")"; then
    exit 2
  fi
  while IFS= read -r file; do
    [ -n "$file" ] && report "edited in merge $merge: $file"
  done <<<"$edited"
done

exit "$found"
