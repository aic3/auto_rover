#!/usr/bin/env bash
# List what changed after a reviewed commit, other than docs/status/ and
# clean merges from main. The steward runs it before merging: anything it
# prints needs a code review first.
#
#   tools/unreviewed_changes.sh REVIEWED [MAIN_REF]
#
# REVIEWED is the commit_id of the latest pr-review review. MAIN_REF defaults
# to origin/main, which you should fetch first. Exits 1 if it printed anything.
# Needs git 2.36 or newer for --remerge-diff.
set -euo pipefail

reviewed="$1"
main_ref="${2:-origin/main}"
found=0

report() { echo "$1"; found=1; }

# Files changed by the branch's own commits. --no-renames lists both sides of
# a rename, so moving a file into docs/status/ still shows where it came from.
while IFS= read -r file; do
  [ -z "$file" ] && continue
  case "$file" in
    docs/status/*) ;;
    *) report "changed: $file" ;;
  esac
done < <(git log --first-parent --no-merges --no-renames --format= --name-only "$reviewed..HEAD" | sort -u)

# Merges must bring in main and nothing else, with no hand edits.
for merge in $(git rev-list --first-parent --merges "$reviewed..HEAD"); do
  if ! git merge-base --is-ancestor "$merge^2" "$main_ref"; then
    report "merge not from $main_ref: $merge"
  fi
  while IFS= read -r file; do
    [ -n "$file" ] && report "edited in merge $merge: $file"
  done < <(git show --remerge-diff --format= --name-only "$merge")
done

exit "$found"
