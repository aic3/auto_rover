---
name: status-review
description: Write the status review for a TwinRover stage. It covers what the stage did, what changed since the previous review, and what's left on the roadmap. Use it at the end of every stage, which means every PR we merge, once its code is reviewed and before it merges.
---

# Writing a status review

The repo owner asked on 2026-12-03 for a status review after each stage. A stage is one PR we take from opened to merged. The review is committed on the PR branch after the code is reviewed, so it lands on `main` with the work it describes. Reviews live in `docs/status/`, and [docs/status/README.md](../../../docs/status/README.md) has the format.

## When

Write it once the PR is otherwise ready to merge. That means the code review findings are fixed and the re-review is done. Write it before the final CI run, because the commit has to pass CI like any other. If the PR changes again after that, update the review in the same PR.

## Steps

1. Find the previous review: the highest-numbered file in `docs/status/`. The new file is the next number: `docs/status/NNNN-YYYY-MM-DD-<slug>.md`, where the slug is a few words from the PR title.
2. Gather the facts. Don't write from memory.
   - Commits and diff size: `git log --oneline origin/main..HEAD` and `git diff --stat origin/main...HEAD`.
   - CI on the last reviewed commit: `gh api repos/aic3/auto_rover/commits/SHA/check-runs`. The reviewed commit is the `commit_id` of the latest `pr-review` review. The `steward` skill shows how to find it. Record the test counts from the job logs and name the commit. The review can't report its own commit's CI.
   - Review findings and how each was handled, from the PR's review threads.
   - Issues the PR closes or moves forward.
3. Generate the roadmap section:

   ```bash
   python3 tools/roadmap_status.py --previous docs/status/<previous review>.md
   ```

   Paste its output in as it is. It counts done and open items per iteration from `docs/iterations.md`, lists what's still open in the current iteration, and lists the checklist items that changed since the previous review.

   Don't edit `docs/iterations.md` here. Its checklist changes with the code, before the last re-review, so the reviewer checks every tick. If you find it out of date now, update it, push, and re-review that change before you write the status review.
4. Write the other sections by hand, following the format in the README. Be concrete. Give numbers with units, file names, issue and PR links, and the measured result for each claim. Say plainly what isn't verified, such as anything that needs Unity, Nav2 in the sim, or hardware.
5. Run `python3 tools/check_prose.py`, commit the file as "Add status review NNNN", and push.

## After the merge

Tell the owner in chat in a few lines: what the stage did, what's next, and any risks. Link the review file on `main`.
